from __future__ import annotations

import unittest
from unittest.mock import patch

import httpx

from matteraio import (
    ApiError,
    AuthError,
    MattermostClient,
    MattermostError,
    RateLimitError,
    ResponseValidationError,
    TransportError,
)


class MattermostClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_users_me_uses_bearer_auth(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/v4/users/me")
            self.assertEqual(request.headers["Authorization"], "Bearer token-123")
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
            user = await client.users.me()

        self.assertEqual(user.id, "user-1")
        self.assertEqual(user.username, "alice")

    async def test_init_session_fetches_and_caches_current_bot(self) -> None:
        request_count = 0

        async def handler(request: httpx.Request) -> httpx.Response:
            nonlocal request_count
            request_count += 1
            self.assertEqual(request.url.path, "/api/v4/users/me")
            self.assertEqual(request.headers["Authorization"], "Bearer token-123")
            return httpx.Response(
                200,
                json={"id": "bot-1", "username": "release-bot", "email": "bot@example.com"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            first = await client.init_session()
            second = await client.init_session()
            required = client.require_session()

        self.assertIs(first, second)
        self.assertIs(first, required)
        self.assertEqual(first.user_id, "bot-1")
        self.assertEqual(first.username, "release-bot")
        self.assertEqual(first.email, "bot@example.com")
        self.assertEqual(request_count, 1)

    async def test_require_session_requires_init_session(self) -> None:
        transport = httpx.MockTransport(lambda request: httpx.Response(500))

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(MattermostError):
                client.require_session()

    async def test_auth_error_is_raised_with_payload_details(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                401,
                json={
                    "id": "api.context.session_expired.app_error",
                    "message": "Invalid or expired session.",
                    "request_id": "req-123",
                    "status_code": 401,
                },
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "bad-token",
            transport=transport,
        ) as client:
            with self.assertRaises(AuthError) as exc_info:
                await client.users.me()

        self.assertEqual(exc_info.exception.status_code, 401)
        self.assertEqual(exc_info.exception.error_id, "api.context.session_expired.app_error")
        self.assertEqual(exc_info.exception.request_id, "req-123")

    async def test_api_error_uses_request_id_header_when_payload_omits_it(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                404,
                headers={"X-Request-Id": "req-header"},
                json={
                    "id": "api.context.not_found.app_error",
                    "message": "Not found.",
                    "status_code": 404,
                },
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(ApiError) as exc_info:
                await client.users.me()

        self.assertEqual(exc_info.exception.request_id, "req-header")

    async def test_response_validation_error_includes_request_context(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.url.path, "/api/v4/users/me")
            return httpx.Response(
                200,
                headers={"X-Request-Id": "req-456"},
                json={"id": "user-1"},
            )

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(ResponseValidationError) as exc_info:
                await client.users.me()

        self.assertEqual(exc_info.exception.method, "GET")
        self.assertEqual(exc_info.exception.path, "/api/v4/users/me")
        self.assertEqual(exc_info.exception.status_code, 200)
        self.assertEqual(exc_info.exception.request_id, "req-456")
        self.assertIn("user-1", exc_info.exception.raw_body or "")

    async def test_transport_errors_are_wrapped(self) -> None:
        async def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("boom", request=request)

        transport = httpx.MockTransport(handler)

        async with MattermostClient(
            "https://mattermost.example.com",
            "token-123",
            transport=transport,
        ) as client:
            with self.assertRaises(TransportError):
                await client.users.me()

    async def test_redirect_is_not_a_file_or_an_error_body_to_log(self) -> None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(302, headers={"Location": "/login"}, text="private page")
        )
        async with MattermostClient("https://example.org", transport=transport) as client:
            with self.assertRaises(ApiError) as caught:
                await client.files.download("file")
        self.assertEqual(caught.exception.status_code, 302)
        self.assertNotIn("private page", str(caught.exception))

    async def test_rate_limit_dates_and_invalid_delays(self) -> None:
        for value, expected in [
            ("12", 12.0),
            ("1.5", 1.5),
            ("-1", None),
            ("inf", None),
            ("NaN", None),
            ("bad", None),
            ("Sun, 06 Nov 1994 08:49:37 GMT", 0.0),
            ("Sun, 06 Nov 1994 08:50:07 GMT", 30.0),
        ]:
            with (
                self.subTest(value=value),
                patch("matteraio._responses.time", return_value=784111777),
            ):
                transport = httpx.MockTransport(
                    lambda request: httpx.Response(429, headers={"Retry-After": value})
                )
                async with MattermostClient("https://example.org", transport=transport) as client:
                    with self.assertRaises(RateLimitError) as caught:
                        await client.users.me()
                self.assertEqual(caught.exception.retry_after, expected)

    async def test_invalid_path_segments_never_reach_transport(self) -> None:
        def unexpected(request: httpx.Request) -> httpx.Response:
            raise AssertionError("Invalid path segment reached HTTP transport")

        async with MattermostClient(
            "https://example.org", transport=httpx.MockTransport(unexpected)
        ) as client:
            for segment in ("", ".", ".."):
                with self.subTest(segment=segment), self.assertRaises(ValueError):
                    await client.users.get(segment)

    async def test_rate_limit_propagates_delay_and_request_id(self) -> None:
        transport = httpx.MockTransport(
            lambda request: httpx.Response(
                429, headers={"Retry-After": "30", "X-Request-Id": "request-1"}, text="private data"
            )
        )
        async with MattermostClient("https://example.org", transport=transport) as client:
            with self.assertRaises(RateLimitError) as caught:
                await client.users.me()
        self.assertEqual(caught.exception.retry_after, 30)
        self.assertEqual(caught.exception.request_id, "request-1")
        self.assertNotIn("private data", str(caught.exception))

    async def test_list_validation_retains_request_context(self) -> None:
        for body in (b'{"unexpected":[]}', b'{"channels":[{}]}', b"not-json"):
            with self.subTest(body=body):
                transport = httpx.MockTransport(
                    lambda request: httpx.Response(
                        200, content=body, headers={"X-Request-Id": "request-2"}
                    )
                )
                async with MattermostClient("https://example.org", transport=transport) as client:
                    with self.assertRaises(ResponseValidationError) as caught:
                        await client.channels.search_all("example")
                self.assertEqual(caught.exception.method, "POST")
                self.assertEqual(
                    caught.exception.path, "/api/v4/channels/search?system_console=true"
                )
                self.assertEqual(caught.exception.request_id, "request-2")
                self.assertEqual(caught.exception.raw_body, body.decode())
