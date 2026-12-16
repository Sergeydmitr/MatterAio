from __future__ import annotations

import json
import unittest

import httpx

from matteraio import (
    LoginResponse,
    MattermostClient,
    MattermostConfig,
    MattermostError,
    User,
    UserLoginRequest,
    WebSocketCommand,
)


class UsersResourceTests(unittest.IsolatedAsyncioTestCase):
    async def test_login_sends_credentials_and_stores_session_token(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v4/users/login":
                self.assertEqual(request.method, "POST")
                self.assertNotIn("Authorization", request.headers)
                self.assertEqual(
                    json.loads(request.read()),
                    {"login_id": "alice@example.com", "password": "secret", "token": "123456"},
                )
                return httpx.Response(
                    201,
                    headers={"Token": "session-token"},
                    json={"id": "user-1", "username": "alice", "email": "alice@example.com"},
                )

            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/api/v4/users/me")
            self.assertEqual(request.headers["Authorization"], "Bearer session-token")
            return httpx.Response(
                200,
                json={"id": "user-1", "username": "alice", "email": "alice@example.com"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            transport=transport,
        ) as client:
            login = await client.users.login(
                login_id="alice@example.com",
                password="secret",
                token="123456",
            )
            user = await client.users.me()

        self.assertEqual(login.token, "session-token")
        self.assertEqual(login.user.username, "alice")
        self.assertEqual(user.id, "user-1")

    async def test_login_initializes_cached_session(self) -> None:
        request_count = 0

        async def handler(request: httpx.Request) -> httpx.Response:
            nonlocal request_count
            request_count += 1
            self.assertEqual(request.url.path, "/api/v4/users/login")
            return httpx.Response(
                201,
                headers={"Token": "session-token"},
                json={"id": "user-1", "username": "alice", "email": "alice@example.com"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            transport=transport,
        ) as client:
            login = await client.users.login(login_id="alice@example.com", password="secret")
            session = await client.init_session()

        self.assertEqual(login.user.id, "user-1")
        self.assertEqual(session.user_id, "user-1")
        self.assertEqual(session.username, "alice")
        self.assertEqual(request_count, 1)

    async def test_login_is_rejected_when_client_already_has_token(self) -> None:
        request_count = 0

        async def handler(request: httpx.Request) -> httpx.Response:
            nonlocal request_count
            request_count += 1
            return httpx.Response(500)

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(MattermostError):
                await client.users.login(login_id="alice@example.com", password="secret")

        self.assertEqual(request_count, 0)

    async def test_login_requires_token_header(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                201,
                json={"id": "user-1", "username": "alice", "email": "alice@example.com"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            transport=transport,
        ) as client:
            with self.assertRaises(MattermostError):
                await client.users.login(login_id="alice@example.com", password="secret")

    async def test_get_user_lookup_endpoints_return_typed_users(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/api/v4/users/user-1":
                return httpx.Response(200, json={"id": "user-1", "username": "alice"})

            if request.url.path == "/api/v4/users/username/alice":
                return httpx.Response(200, json={"id": "user-1", "username": "alice"})

            self.assertEqual(request.url.raw_path, b"/api/v4/users/email/alice%40example.com")
            return httpx.Response(
                200,
                json={"id": "user-1", "username": "alice", "email": "alice@example.com"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            by_id = await client.users.get("user-1")
            by_username = await client.users.get_by_username("alice")
            by_email = await client.users.get_by_email("alice@example.com")

        self.assertEqual(by_id.username, "alice")
        self.assertEqual(by_username.id, "user-1")
        self.assertEqual(by_email.email, "alice@example.com")

    async def test_user_lookup_paths_quote_segments(self) -> None:
        calls: list[bytes] = []

        async def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.raw_path)
            return httpx.Response(200, json={"id": "user-1", "username": "alice"})

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            await client.users.get("user/1")
            await client.users.get_by_username("alice/bob")
            await client.users.get_by_email("alice+ops@example.com")

        self.assertEqual(
            calls,
            [
                b"/api/v4/users/user%2F1",
                b"/api/v4/users/username/alice%2Fbob",
                b"/api/v4/users/email/alice%2Bops%40example.com",
            ],
        )

    async def test_search_users_sends_expected_criteria(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.method, "POST")
            self.assertEqual(request.url.path, "/api/v4/users/search")
            self.assertEqual(
                json.loads(request.read()),
                {
                    "term": "ali",
                    "team_id": "team-1",
                    "not_in_channel_id": "channel-1",
                    "allow_inactive": True,
                    "limit": 5,
                },
            )
            return httpx.Response(
                200,
                json=[
                    {"id": "user-1", "username": "alice", "email": "alice@example.com"},
                    {"id": "user-2", "username": "alina", "email": "alina@example.com"},
                ],
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            users = await client.users.search(
                "ali",
                team_id="team-1",
                not_in_channel_id="channel-1",
                allow_inactive=True,
                limit=5,
            )

        self.assertEqual([user.username for user in users], ["alice", "alina"])

    def test_credentials_are_hidden_but_serialization_is_preserved(self) -> None:
        secret = "sensitive-value"
        config = MattermostConfig("https://example.org", secret)
        login = UserLoginRequest(login_id="test", password=secret, token=secret)
        response = LoginResponse(user=User(id="u", username="test"), token=secret)
        command = WebSocketCommand(seq=1, action="authentication_challenge", data={"token": secret})
        for item in (config, login, response, command):
            self.assertNotIn(secret, repr(item))
            self.assertNotIn(secret, str(item))
        self.assertEqual(login.model_dump()["password"], secret)
        self.assertEqual(response.token, secret)
        self.assertEqual(command.model_dump()["data"]["token"], secret)

    async def test_blank_token_does_not_initialize_session(self) -> None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                200, headers={"Token": " "}, json={"id": "u", "username": "test"}
            )
        )
        async with MattermostClient("https://example.org", transport=transport) as client:
            with self.assertRaises(MattermostError):
                await client.users.login(login_id="test", password="secret")
            self.assertIsNone(client.bot_session)
            self.assertFalse(client.config.token)
