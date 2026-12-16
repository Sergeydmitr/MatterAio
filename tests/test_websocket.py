from __future__ import annotations

import asyncio
import json
import unittest
from collections.abc import Awaitable
from ssl import SSLCertVerificationError
from typing import Any, cast
from unittest.mock import AsyncMock, patch

from websockets.datastructures import Headers
from websockets.exceptions import (
    ConnectionClosedError,
    InvalidStatus,
    InvalidURI,
    WebSocketException,
)
from websockets.frames import Close
from websockets.http11 import Response

from matteraio import (
    HelloEvent,
    MattermostEventDispatcher,
    MattermostWebSocketClient,
    PostedEvent,
    WebSocketConnectionError,
    WebSocketDisconnectedError,
    WebSocketMessage,
    WebSocketNotConnectedError,
    WebSocketProtocolError,
    WebSocketReplyError,
    WebSocketTimeoutError,
    parse_websocket_event,
)


class FakeWebSocketConnection:
    def __init__(self, incoming: list[Any]) -> None:
        self.incoming = incoming
        self.sent: list[str] = []
        self.closed = False
        self.close_code: int | None = None
        self.close_reason: str | None = None
        self.ping_payloads: list[str | bytes | bytearray | memoryview | None] = []

    async def send(self, message: str) -> None:
        self.sent.append(message)

    async def recv(self) -> Any:
        return self.incoming.pop(0)

    async def ping(
        self,
        data: str | bytes | bytearray | memoryview | None = None,
    ) -> Awaitable[float]:
        self.ping_payloads.append(data)

        async def waiter() -> float:
            return 0.05

        return waiter()

    async def close(self, code: int = 1000, reason: str = "") -> None:
        self.closed = True
        self.close_code = code
        self.close_reason = reason


class MattermostWebSocketClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_authenticate_sends_expected_command_and_parses_messages(self) -> None:
        fake_connection = FakeWebSocketConnection(
            incoming=[
                json.dumps(
                    {
                        "event": "hello",
                        "data": {
                            "connection_id": "conn-1",
                            "server_version": "11.6.0",
                        },
                        "seq": 0,
                    }
                ),
                json.dumps({"status": "OK", "seq_reply": 1}),
            ]
        )

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            self.assertEqual(uri, "wss://mattermost.example.com/api/v4/websocket")
            self.assertEqual(kwargs["ping_interval"], 20.0)
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            seq = await client.authenticate()
            hello = await client.receive_message()
            ack = await client.receive_message()
            await client.aclose()

        self.assertEqual(seq, 1)
        self.assertEqual(
            json.loads(fake_connection.sent[0]),
            {
                "seq": 1,
                "action": "authentication_challenge",
                "data": {"token": "token-123"},
            },
        )
        self.assertTrue(hello.is_event)
        self.assertEqual(hello.event, "hello")
        self.assertEqual(hello.data["connection_id"], "conn-1")
        self.assertTrue(ack.is_reply)
        self.assertEqual(ack.status, "OK")
        self.assertEqual(ack.seq_reply, 1)
        self.assertTrue(fake_connection.closed)

    async def test_send_command_requires_open_connection(self) -> None:
        client = MattermostWebSocketClient(
            "https://mattermost.example.com",
            "token-123",
        )

        with self.assertRaises(WebSocketNotConnectedError):
            await client.send_command("authentication_challenge", {"token": "token-123"})

    async def test_receive_json_rejects_binary_frames(self) -> None:
        fake_connection = FakeWebSocketConnection(incoming=[b"\x00\x01"])

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            with self.assertRaises(WebSocketProtocolError):
                await client.receive_json()

    async def test_receive_message_wraps_schema_errors_as_protocol_errors(self) -> None:
        fake_connection = FakeWebSocketConnection(incoming=[json.dumps({"status": []})])

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            with self.assertRaisesRegex(WebSocketProtocolError, "unexpected message"):
                await client.receive_message()

    async def test_reconnect_retries_with_backoff(self) -> None:
        connected = FakeWebSocketConnection(incoming=[])
        sleep_calls: list[float] = []
        attempts = 0

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise OSError("temporary failure")
            return connected

        async def fake_sleep(delay: float) -> None:
            sleep_calls.append(delay)

        with (
            patch("matteraio.websocket._SameOriginConnect", new=fake_connect),
            patch("matteraio.websocket.asyncio.sleep", new=fake_sleep),
        ):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
                reconnect_initial_delay=1.0,
                reconnect_max_delay=4.0,
                reconnect_max_attempts=3,
            )
            await client.reconnect()

        self.assertTrue(client.is_connected)
        self.assertEqual(attempts, 3)
        self.assertEqual(sleep_calls, [1.0, 2.0])

    async def test_reconnect_restores_authentication_if_it_was_requested(self) -> None:
        first = FakeWebSocketConnection(incoming=[])
        second = FakeWebSocketConnection(incoming=[])
        connections = [first, second]

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return connections.pop(0)

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            await client.authenticate()
            await client.reconnect()

        self.assertTrue(first.closed)
        self.assertEqual(
            json.loads(second.sent[0]),
            {
                "seq": 2,
                "action": "authentication_challenge",
                "data": {"token": "token-123"},
            },
        )

    async def test_ping_returns_latency(self) -> None:
        fake_connection = FakeWebSocketConnection(incoming=[])

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            latency = await client.ping("heartbeat")

        self.assertEqual(latency, 0.05)
        self.assertEqual(fake_connection.ping_payloads, ["heartbeat"])

    async def test_receive_json_raises_timeout_error(self) -> None:
        class SlowWebSocketConnection(FakeWebSocketConnection):
            async def recv(self) -> Any:
                await asyncio.sleep(1)
                return {}

        fake_connection = SlowWebSocketConnection(incoming=[])

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            with self.assertRaises(WebSocketTimeoutError):
                await client.receive_json(timeout=0.01)

    async def test_receive_json_marks_connection_closed(self) -> None:
        fake_connection = FakeWebSocketConnection(incoming=[])

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()

        fake_connection.close_code = 1001
        fake_connection.close_reason = "server restart"

        with self.assertRaises(WebSocketDisconnectedError) as exc_info:
            await client.send_command("user_typing")

        self.assertEqual(exc_info.exception.close_code, 1001)
        self.assertEqual(exc_info.exception.close_reason, "server restart")

    async def test_receive_event_parses_hello_event(self) -> None:
        fake_connection = FakeWebSocketConnection(
            incoming=[
                json.dumps(
                    {
                        "event": "hello",
                        "data": {
                            "connection_id": "conn-1",
                            "server_version": "11.6.0",
                        },
                        "broadcast": {
                            "user_id": "user-1",
                            "channel_id": "",
                            "team_id": "",
                            "connection_id": "",
                            "omit_connection_id": "",
                        },
                        "seq": 7,
                    }
                )
            ]
        )

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            event = cast(HelloEvent, await client.receive_event())

        self.assertIsInstance(event, HelloEvent)
        self.assertEqual(event.data.connection_id, "conn-1")
        self.assertEqual(event.seq, 7)

    async def test_receive_event_accepts_hello_without_connection_id(self) -> None:
        fake_connection = FakeWebSocketConnection(
            incoming=[
                json.dumps(
                    {
                        "event": "hello",
                        "data": {"server_version": "3.6.0"},
                        "seq": 0,
                    }
                )
            ]
        )

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            event = cast(HelloEvent, await client.receive_event())

        self.assertIsInstance(event, HelloEvent)
        self.assertIsNone(event.data.connection_id)

    async def test_receive_event_wraps_typed_event_schema_errors(self) -> None:
        fake_connection = FakeWebSocketConnection(
            incoming=[json.dumps({"event": "hello", "data": {}, "seq": 0})]
        )

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            with self.assertRaisesRegex(WebSocketProtocolError, "unexpected event"):
                await client.receive_event()

    async def test_receive_event_parses_posted_event(self) -> None:
        fake_connection = FakeWebSocketConnection(
            incoming=[
                json.dumps(
                    {
                        "event": "posted",
                        "data": {
                            "channel_display_name": "Town Square",
                            "channel_name": "town-square",
                            "channel_type": "O",
                            "mentions": '["user-1"]',
                            "post": json.dumps(
                                {
                                    "id": "post-1",
                                    "channel_id": "channel-1",
                                    "message": "hello",
                                    "user_id": "user-2",
                                }
                            ),
                            "sender_name": "alice",
                            "set_online": True,
                            "team_id": "team-1",
                        },
                        "broadcast": {
                            "channel_id": "channel-1",
                            "user_id": "",
                        },
                        "seq": 8,
                    }
                )
            ]
        )

        async def fake_connect(uri: str, **kwargs: Any) -> FakeWebSocketConnection:
            return fake_connection

        with patch("matteraio.websocket._SameOriginConnect", new=fake_connect):
            client = MattermostWebSocketClient(
                "https://mattermost.example.com",
                "token-123",
            )
            await client.connect()
            event = cast(PostedEvent, await client.receive_event())

        self.assertIsInstance(event, PostedEvent)
        self.assertEqual(event.data.post.id, "post-1")
        self.assertEqual(event.data.post.message, "hello")
        self.assertEqual(event.data.mentions, ["user-1"])
        self.assertEqual(event.data.team_id, "team-1")

    def test_parse_websocket_event_returns_generic_message_for_unknown_event(self) -> None:
        message = WebSocketMessage.model_validate(
            {
                "event": "preferences_changed",
                "data": {"user_id": "user-1"},
                "seq": 9,
            }
        )

        parsed = parse_websocket_event(message)

        self.assertIs(parsed, message)

    def test_websocket_fail_reply_preserves_error_details(self) -> None:
        message = WebSocketMessage.model_validate(
            {
                "status": "FAIL",
                "seq_reply": 2,
                "error": {
                    "id": "api.websocket.invalid_action.app_error",
                    "message": "Invalid action.",
                    "request_id": "req-789",
                    "status_code": 400,
                },
            }
        )

        self.assertEqual(
            message.error,
            WebSocketReplyError(
                id="api.websocket.invalid_action.app_error",
                message="Invalid action.",
                request_id="req-789",
                status_code=400,
            ),
        )

    async def test_reconnect_stops_on_permanent_failures(self) -> None:
        for error in (
            InvalidURI("invalid", "invalid address"),
            SSLCertVerificationError("invalid certificate"),
            InvalidStatus(Response(403, "Forbidden", Headers())),
        ):
            client = MattermostWebSocketClient(
                "https://example.org", "token", reconnect_max_attempts=2, reconnect_initial_delay=0
            )
            with patch(
                "matteraio.websocket._SameOriginConnect", new=AsyncMock(side_effect=error)
            ) as opening:
                with self.assertRaises(WebSocketConnectionError):
                    await client.reconnect()
                opening.assert_awaited_once()

    async def test_reconnect_closes_socket_on_cancelled_authentication(self) -> None:
        first = FakeWebSocketConnection([])
        second = FakeWebSocketConnection([])
        client = MattermostWebSocketClient("https://example.org", "token")
        with patch(
            "matteraio.websocket._SameOriginConnect", new=AsyncMock(side_effect=[first, second])
        ):
            await client.connect()
            await client.authenticate()
            with patch.object(second, "send", side_effect=asyncio.CancelledError):
                with self.assertRaises(asyncio.CancelledError):
                    await client.reconnect()
        self.assertTrue(first.closed)
        self.assertTrue(second.closed)
        self.assertFalse(client.is_connected)

    async def test_dispatcher_only_closes_connections_it_opens(self) -> None:
        for already_open in (True, False):
            socket = FakeWebSocketConnection([])
            client = MattermostWebSocketClient("https://example.org", "token")
            dispatcher = MattermostEventDispatcher()
            with patch(
                "matteraio.websocket._SameOriginConnect", new=AsyncMock(return_value=socket)
            ):
                if already_open:
                    await client.connect()
                with patch.object(dispatcher, "dispatch_next", side_effect=asyncio.CancelledError):
                    with self.assertRaises(asyncio.CancelledError):
                        await dispatcher.start(client)
                self.assertEqual(socket.closed, not already_open)
                await client.aclose()

    async def test_redirect_must_preserve_websocket_origin(self) -> None:
        from matteraio.websocket import _SameOriginConnect

        opening = _SameOriginConnect("wss://example.org/api/v4/websocket")
        for location in ("wss://other.example.org/socket", "wss://example.org:9000/socket"):
            error = InvalidStatus(Response(302, "Found", Headers({"Location": location})))
            self.assertIs(opening.process_redirect(error), error)
        local = InvalidStatus(Response(302, "Found", Headers({"Location": "/socket"})))
        self.assertEqual(opening.process_redirect(local), "wss://example.org/socket")

    async def test_reconnect_retries_temporary_http_failure(self) -> None:
        error = InvalidStatus(Response(503, "Unavailable", Headers()))
        client = MattermostWebSocketClient(
            "https://example.org", "token", reconnect_max_attempts=2, reconnect_initial_delay=0
        )
        with patch(
            "matteraio.websocket._SameOriginConnect",
            new=AsyncMock(side_effect=[error, FakeWebSocketConnection([])]),
        ):
            await client.reconnect()
            self.assertTrue(client.is_connected)
            await client.aclose()

    async def test_context_manager_preserves_remote_close_details(self) -> None:
        socket = FakeWebSocketConnection([])
        with patch("matteraio.websocket._SameOriginConnect", new=AsyncMock(return_value=socket)):
            async with MattermostWebSocketClient("https://example.org", "token") as client:
                self.assertIsNone(client.close_code)
                self.assertIsNone(client.close_reason)
                with self.assertRaises(WebSocketProtocolError):
                    await client.connect()
                socket.close_code = 1001
                socket.close_reason = "going away"
                self.assertEqual(client.close_code, 1001)
                self.assertEqual(client.close_reason, "going away")
        self.assertTrue(socket.closed)
        self.assertFalse(client.is_connected)

    async def test_malformed_frames_do_not_prevent_next_read(self) -> None:
        socket = FakeWebSocketConnection(["{", "[]", '{"event":"future_event"}'])
        with patch("matteraio.websocket._SameOriginConnect", new=AsyncMock(return_value=socket)):
            async with MattermostWebSocketClient("https://example.org", "token") as client:
                for reason in ("invalid JSON", "non-object"):
                    with self.assertRaisesRegex(WebSocketProtocolError, reason):
                        await client.receive_json()
                message = await client.receive_message()
                self.assertIs(message.parse_event(), message)

    async def test_disconnection_during_io_preserves_close_details(self) -> None:
        for method in ("send", "recv", "ping"):
            socket = FakeWebSocketConnection([])
            error = ConnectionClosedError(Close(1011, "server error"), None)
            with (
                self.subTest(method=method),
                patch("matteraio.websocket._SameOriginConnect", new=AsyncMock(return_value=socket)),
                patch.object(socket, method, side_effect=error),
            ):
                async with MattermostWebSocketClient("https://example.org", "token") as client:
                    with self.assertRaises(WebSocketDisconnectedError) as caught:
                        if method == "send":
                            await client.send_command("ping")
                        elif method == "recv":
                            await client.receive_json()
                        else:
                            await client.ping()
                    self.assertFalse(client.is_connected)
                    self.assertEqual(caught.exception.close_code, 1011)
                    self.assertEqual(client.close_reason, "server error")

    async def test_websocket_errors_are_wrapped(self) -> None:
        socket = FakeWebSocketConnection([])
        with patch("matteraio.websocket._SameOriginConnect", new=AsyncMock(return_value=socket)):
            async with MattermostWebSocketClient("https://example.org", "token") as client:
                for method in ("send", "recv", "ping"):
                    error = WebSocketException("failure")
                    with (
                        self.subTest(method=method),
                        patch.object(socket, method, side_effect=error),
                    ):
                        with self.assertRaises(WebSocketConnectionError) as caught:
                            if method == "send":
                                await client.send_command("ping")
                            elif method == "recv":
                                await client.receive_json()
                            else:
                                await client.ping()
                        self.assertIs(caught.exception.__cause__, error)

    async def test_reconnect_respects_attempt_limit(self) -> None:
        opening = AsyncMock(side_effect=OSError("unavailable"))
        client = MattermostWebSocketClient("https://example.org", "token", reconnect_max_attempts=2)
        with (
            patch("matteraio.websocket._SameOriginConnect", new=opening),
            patch("matteraio.websocket.asyncio.sleep") as sleep,
        ):
            with self.assertRaises(WebSocketConnectionError):
                await client.reconnect()
            self.assertEqual(opening.await_count, 2)
            sleep.assert_awaited_once_with(1.0)

    def test_posted_event_accepts_decoded_mentions_and_post(self) -> None:
        message = WebSocketMessage(
            event="posted",
            data={"mentions": ["u1"], "post": {"id": "p1", "channel_id": "c1", "message": "hi"}},
        )
        event = message.parse_event()
        assert isinstance(event, PostedEvent)
        self.assertEqual(event.data.mentions, ["u1"])
        self.assertEqual(event.data.post.id, "p1")
