import json
import runpy
from functools import partial
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest

import matteraio
from matteraio import MattermostEventDispatcher, MattermostWebSocketClient, PostedEvent

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


@pytest.fixture
def requests(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[httpx.Request]:
    for key, value in {
        "URL": "https://chat.example.org",
        "TOKEN": "test-token",
        "CHANNEL_ID": "channel",
        "POST_ID": "post",
        "QUERY": "alice",
        "FILE_ID": "file",
        "OUTPUT": str(tmp_path / "output.txt"),
    }.items():
        monkeypatch.setenv("MM_" + key, value)

    calls: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        path = request.url.path.removeprefix("/api/v4")
        post = {"id": "post", "channel_id": "channel", "message": "Hello"}
        if path == "/users/me":
            return httpx.Response(200, json={"id": "bot", "username": "demo"})
        if path == "/users/search":
            return httpx.Response(200, json=[{"id": "user", "username": "alice"}])
        if path == "/posts":
            return httpx.Response(201, json={**post, **json.loads(request.content)})
        if path == "/reactions":
            return httpx.Response(201, json=json.loads(request.content))
        if path == "/files":
            return httpx.Response(201, json={"file_infos": [{"id": "file", "name": "hello.txt"}]})
        if path == "/files/file":
            return httpx.Response(200, content=b"example")
        if path == "/posts/post/thread":
            return httpx.Response(200, json={"posts": {"post": post}})
        if path == "/channels/channel/posts":
            page = int(request.url.params["page"])
            assert page < 2
            ids = [str(i) for i in range(10)] if page == 0 else ["10"]
            return httpx.Response(
                200, json={"order": ids, "posts": {i: {**post, "id": i} for i in ids}}
            )
        raise AssertionError(path)

    monkeypatch.setattr(
        matteraio,
        "MattermostClient",
        partial(matteraio.MattermostClient, transport=httpx.MockTransport(respond)),
    )
    return calls


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("send_message", "Post ID: post"),
        ("read_thread", "post Hello"),
        ("search_users", "@alice"),
        ("error_handling", "@demo"),
        ("async_pagination", "Posts read: 11"),
        ("add_reaction", "post thumbsup"),
        ("upload_file", "File ID: file"),
        ("download_file", "Saved 7 bytes"),
    ],
)
async def test_rest_example(
    name: str,
    expected: str,
    requests: list[httpx.Request],
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    main = runpy.run_path(str(EXAMPLES / f"{name}.py"))["main"]
    await main()
    assert expected in capsys.readouterr().out
    if name == "upload_file":
        assert json.loads(requests[-1].content)["file_ids"] == ["file"]
    if name == "download_file":
        with pytest.raises(FileExistsError):
            await main()
        assert (tmp_path / "output.txt").read_bytes() == b"example"


@pytest.mark.parametrize(
    ("name", "message", "reply"),
    [
        ("echo_bot", "!echo hello", "hello"),
        ("command_bot", "!ping", "pong"),
        ("listen_events", "hello", None),
    ],
)
async def test_event_example(
    name: str,
    message: str,
    reply: str | None,
    monkeypatch: pytest.MonkeyPatch,
    requests: list[httpx.Request],
    capsys: pytest.CaptureFixture[str],
) -> None:
    async def replay(
        dispatcher: MattermostEventDispatcher, socket: MattermostWebSocketClient
    ) -> None:
        for channel, user in [("other", "user"), ("channel", "bot"), ("channel", "user")]:
            post = {
                "id": "post",
                "root_id": "root",
                "channel_id": channel,
                "user_id": user,
                "message": message,
            }
            event = PostedEvent.model_validate(
                {
                    "event": "posted",
                    "data": {"post": post},
                    "broadcast": {"channel_id": channel},
                    "seq": 1,
                }
            )
            await dispatcher.dispatch(event)

    monkeypatch.setattr(MattermostWebSocketClient, "connect", AsyncMock())
    monkeypatch.setattr(MattermostEventDispatcher, "start", replay)
    await runpy.run_path(str(EXAMPLES / f"{name}.py"))["main"]()
    posts = [json.loads(r.content) for r in requests if r.method == "POST"]
    if reply is None:
        assert not posts
        assert capsys.readouterr().out.count("New post: post") == 2
    else:
        assert posts == [{"channel_id": "channel", "root_id": "root", "message": reply}]
