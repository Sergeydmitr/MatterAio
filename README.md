![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

English · [Русский](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md) · [Deutsch](https://github.com/Sergeydmitr/MatterAio/blob/main/README.de.md) · [Français](https://github.com/Sergeydmitr/MatterAio/blob/main/README.fr.md) · [日本語](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ja.md) · [简体中文](https://github.com/Sergeydmitr/MatterAio/blob/main/README.zh-CN.md)

[Documentation](https://sergeydmitr.github.io/MatterAio/) · [API reference](https://sergeydmitr.github.io/MatterAio/endpoints/) · [Changelog](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [Examples](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

[![PyPI](https://img.shields.io/pypi/v/matteraio)](https://pypi.org/project/matteraio/)
[![Python](https://img.shields.io/pypi/pyversions/matteraio)](https://pypi.org/project/matteraio/)
[![Mattermost 10.11+](https://img.shields.io/badge/Mattermost-10.11%2B-316CF4)](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md)
[![CI](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain)
[![Documentation](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml?query=branch%3Amain)
[![Package](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml?query=branch%3Amain)
[![Codecov](https://img.shields.io/codecov/c/github/Sergeydmitr/MatterAio/main?logo=codecov)](https://app.codecov.io/gh/Sergeydmitr/MatterAio)
[![License](https://img.shields.io/github/license/Sergeydmitr/MatterAio)](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
[![Monthly downloads](https://img.shields.io/pypi/dm/matteraio)](https://pypistats.org/packages/matteraio)
[![Context7 Verified](https://img.shields.io/badge/Context7-Verified-16803c)](https://context7.com/sergeydmitr/matteraio)

MatterAio is an async Python client for the Mattermost REST API v4 and WebSocket events. Send build notifications, read channel history or react to new posts. REST methods return typed Pydantic models.

## Installation

Use Python 3.11 or later. Choose one command to install the latest release from PyPI.

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

To install directly from the 1.2.0 branch, use Git and pip.

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## Check your bot token

Create a bot in Mattermost and grant it access to a test channel. Set `MM_URL` to the final HTTPS address of your server. A URL ending in `/api/v4` also works. The REST client rejects redirects.

Provide the bot token in `MM_TOKEN` through your secret manager or enter it in Bash without saving it in shell history.

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

Save this as `bot.py` and run `python bot.py`. It prints the bot’s username without sending a message. The context manager closes the HTTP client on exit.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as client:
        bot = await client.init_session()
        print(f"@{bot.username}")


asyncio.run(main())
```

For password authentication, create the client without `token` and call `await client.users.login(login_id=login, password=password)`. Create a new client when switching credentials.

## Work with channel posts

Set `MM_CHANNEL_ID` to the ID of your test channel. Add either function above `main` in `bot.py`. Inside the `async with` block, call `await send_message(client)` or `await read_history(client)` after `print`.

**Send a message.** Each run creates one post and prints its ID. The bot needs permission to post in this channel.

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**Read history.** The iterator requests pages as needed and stops at a short or empty page. For one page, call `await client.posts.list(channel_id, page=0, per_page=100)` with your channel ID. Page sizes range from 1 to 200.

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## Listen for WebSocket events

Run this as a separate script using the same `MM_URL` and `MM_TOKEN`. Send a message in a channel the bot can read. The handler prints the channel and post IDs. Press Ctrl+C to stop.

```python
import asyncio
import os

from matteraio import MattermostEventDispatcher, MattermostWebSocketClient, PostedEvent

dispatcher = MattermostEventDispatcher()


@dispatcher.on(PostedEvent)
async def on_posted(event: PostedEvent) -> None:
    post = event.data.post
    print(post.channel_id, post.id)


async def main() -> None:
    async with MattermostWebSocketClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as websocket:
        await dispatcher.start(websocket)


asyncio.run(main())
```

The dispatcher authenticates on startup. See the [WebSocket reference](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/endpoints/websocket.md) for typed events, filters and explicit reconnection.

## Handling errors

| Exception | What to check |
| --- | --- |
| `AuthError` | Check the token (401) or channel permissions (403). |
| `RateLimitError` | On HTTP 429, inspect `retry_after` in seconds. It may be `None`. |
| `TransportError` | Check connectivity before retrying. A timed-out write may have succeeded. |
| `ResponseValidationError` | Check the server response schema. Avoid logging raw bodies. |
| `WebSocketError` | Check the connection and authentication before reconnecting. |

## Compatibility

MatterAio 1.2.0 targets Mattermost 10.11 and later. CI tests the minimum series, active ESR releases and the latest stable series. Mattermost 10.11 has reached end of support. Choose a maintained version for production. See the [server matrix and API differences](https://github.com/Sergeydmitr/MatterAio/blob/main/docs/compatibility.md).

CI runs Python 3.11–3.15 on Ubuntu and Python 3.15 on Windows. Each run selects the latest stable patch available for that platform.

## Documentation for AI assistants

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## Development

After editing guides or example scripts, refresh the Markdown for Context7 and commit `ai/guides.md`.

```bash
python scripts/build_ai_docs.py --update
```

Build both languages and preview the site at [localhost:8000](http://localhost:8000/).

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

From the repository root, install [uv](https://docs.astral.sh/uv/getting-started/installation/) and run the local checks.

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

Unit tests must cover at least 95% of lines and 90% of branches. Open `htmlcov/index.html` locally or download the `coverage` artifact from a completed [CI run](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain).

### Integration tests

Use a fresh Docker Compose stack for each server version. The tests create accounts, teams, channels, files and posts. Run them only against a disposable local server. The last command removes the test containers and volumes.

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## Contributing

[Report an issue](https://github.com/Sergeydmitr/MatterAio/issues) with a minimal example and the Python, MatterAio and Mattermost versions. Remove tokens and private data. For pull requests, add a regression test and run the local checks.

## License

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
