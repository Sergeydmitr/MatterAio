# Send your first post

Use Python 3.11 or later and a Mattermost bot that can post in a test channel.
See the [server compatibility matrix](https://sergeydmitr.github.io/MatterAio/compatibility/) for version details.

## Install MatterAio

**pip**

```bash
python -m pip install matteraio
```

**uv**

```bash
uv add matteraio
```

**Poetry**

```bash
poetry add matteraio
```

## Configure the bot

In Bash, replace the server URL and channel ID below. Use the final HTTPS URL
because the REST client rejects redirects. Enter your bot token at the prompt.

```bash
export MM_URL="https://chat.example.org"
export MM_CHANNEL_ID="your-channel-id"
read -rsp "Mattermost bot token: " MM_TOKEN && echo
export MM_TOKEN
```

**Running outside a test channel**

Each run publishes a real message. Check the channel ID before running the script.
Keep the token out of source control and use a secret manager for deployed bots.

## Publish a greeting

Save this as `send_message.py`. The call to `client.posts.create` returns a typed `Post`.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        post = await client.posts.create(
            channel_id=os.environ["MM_CHANNEL_ID"], message="Hello from MatterAio!"
        )
        print("Post ID:", post.id)


if __name__ == "__main__":
    asyncio.run(main())
```

Run it in the same shell using the package manager you chose above.

**pip**

```bash
python send_message.py
```

**uv**

```bash
uv run python send_message.py
```

**Poetry**

```bash
poetry run python send_message.py
```

Look for **Hello from MatterAio!** in the
channel and the post ID in your terminal.

## Next steps

- Save the ID as `MM_POST_ID` to [read the thread](https://sergeydmitr.github.io/MatterAio/examples/#thread).
- If the request fails, [check authentication and handle errors](https://sergeydmitr.github.io/MatterAio/examples/#errors).
- Keep the same environment to [build a bot](https://sergeydmitr.github.io/MatterAio/bot/). Run `unset MM_TOKEN` when done.

# Build a command bot

Start with the [quickstart environment](https://sergeydmitr.github.io/MatterAio/quickstart/#configure-the-bot).
The bot needs permission to read and post in the selected channel.

## Handle posted events

Save this as `command_bot.py`. The REST client looks up the bot's user ID once.
The handler uses it to ignore the bot's own replies. It filters by channel
before checking the command.

```python
import asyncio
import os

from matteraio import (
    MattermostClient,
    MattermostEventDispatcher,
    MattermostWebSocketClient,
    PostedEvent,
)


async def main() -> None:
    url = os.environ["MM_URL"]
    token = os.environ["MM_TOKEN"]
    channel_id = os.environ["MM_CHANNEL_ID"]
    dispatcher = MattermostEventDispatcher()

    async with MattermostClient(base_url=url, token=token) as client:
        bot = await client.init_session()

        @dispatcher.on(PostedEvent)
        async def on_posted(event: PostedEvent) -> None:
            post = event.data.post
            if post.channel_id != channel_id or not post.user_id or post.user_id == bot.user_id:
                return
            commands = {"!ping": "pong", "!help": "Available commands: !ping, !help"}
            reply = commands.get(post.message.strip())
            if reply is None:
                return
            await client.posts.create(
                channel_id=channel_id, root_id=post.root_id or post.id, message=reply
            )

        async with MattermostWebSocketClient(base_url=url, token=token) as socket:
            await dispatcher.start(socket)


if __name__ == "__main__":
    asyncio.run(main())
```

## Test the conversation

1. Run `python command_bot.py` in your activated environment.
2. Send `!ping` from another account in the test channel.
3. Open the thread to find `pong`. Send `!help` in that thread to see available commands.
4. Press Ctrl+C to stop the script.

For a reply, `post.root_id` identifies the original thread. For a top-level
message, the bot uses `post.id` to start a new thread.

If the connection drops, restart the example. For a long-running service,
review the [WebSocket lifecycle and reconnect API](https://sergeydmitr.github.io/MatterAio/endpoints/websocket/).

# Code examples

Use the [quickstart environment](https://sergeydmitr.github.io/MatterAio/quickstart/#configure-the-bot) and save each script under its displayed filename. Run it with Python in your activated environment. The [examples directory](https://github.com/Sergeydmitr/MatterAio/tree/main/examples) also contains all scripts ready to run.

For a first post or a command handler, see [Send your first post](https://sergeydmitr.github.io/MatterAio/quickstart/) and [Build a command bot](https://sergeydmitr.github.io/MatterAio/bot/).

## Check authentication

Print the bot username or report the cause of a failed request.

```python
import asyncio
import os

from matteraio import ApiError, AuthError, MattermostClient, RateLimitError, TransportError


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        try:
            bot = await client.init_session()
        except AuthError as exc:
            raise SystemExit("Check the bot token and permissions.") from exc
        except RateLimitError as exc:
            raise SystemExit(f"Rate limited. Retry delay in seconds: {exc.retry_after}") from exc
        except ApiError as exc:
            raise SystemExit(f"Mattermost returned HTTP {exc.status_code}") from exc
        except TransportError as exc:
            raise SystemExit("Could not reach Mattermost.") from exc
        print(f"Connected as @{bot.username}")


if __name__ == "__main__":
    asyncio.run(main())
```

## Read channel history

Read up to 25 posts in pages of 10 from MM_CHANNEL_ID.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        count = 0
        async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=10):
            print(post.id, post.create_at)
            count += 1
            if count == 25:
                break
        print("Posts read:", count)


if __name__ == "__main__":
    asyncio.run(main())
```

## Read a thread

Set MM_POST_ID to a post ID. The script prints message text.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        thread = await client.posts.thread(os.environ["MM_POST_ID"])
        for post in sorted(thread.posts.values(), key=lambda item: item.create_at or 0):
            print(post.id, post.message)


if __name__ == "__main__":
    asyncio.run(main())
```

## Add a reaction

Set MM_POST_ID to a test post. This adds a thumbs-up as the bot.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        bot = await client.init_session()
        reaction = await client.reactions.add(
            user_id=bot.user_id, post_id=os.environ["MM_POST_ID"], emoji_name="thumbsup"
        )
        print(reaction.post_id, reaction.emoji_name)


if __name__ == "__main__":
    asyncio.run(main())
```

## Find users

Set MM_QUERY to a search term such as alice.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        users = await client.users.search(os.environ["MM_QUERY"], limit=10)
        for user in users:
            print(user.id, f"@{user.username}")


if __name__ == "__main__":
    asyncio.run(main())
```

## Upload an attachment

Publish a small generated text file in MM_CHANNEL_ID. Save the file ID for the download example.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        channel_id = os.environ["MM_CHANNEL_ID"]
        upload = await client.files.upload(
            channel_id=channel_id,
            filename="hello.txt",
            content=b"Hello from MatterAio!\n",
            content_type="text/plain",
        )
        file_id = upload.file_infos[0].id
        print("File ID:", file_id)
        post = await client.posts.create(
            channel_id=channel_id, message="Example attachment", file_ids=[file_id]
        )
        print("Post ID:", post.id)


if __name__ == "__main__":
    asyncio.run(main())
```

## Download a small file

Set MM_FILE_ID and MM_OUTPUT to the file ID and a new local path. This buffers the file in memory and refuses to overwrite an existing file.

```python
import asyncio
import os
from pathlib import Path

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as client:
        destination = Path(os.environ["MM_OUTPUT"])
        content = await client.files.download(os.environ["MM_FILE_ID"])
        with destination.open("xb") as output:
            output.write(content)
        print(f"Saved {len(content)} bytes to {destination}")


if __name__ == "__main__":
    asyncio.run(main())
```

## Listen for posts

Watch MM_CHANNEL_ID for new post IDs. Press Ctrl+C to stop.

```python
import asyncio
import os

from matteraio import (
    MattermostEventDispatcher,
    MattermostWebSocketClient,
    PostedEvent,
)


async def main() -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    dispatcher = MattermostEventDispatcher()

    @dispatcher.on(PostedEvent)
    async def on_posted(event: PostedEvent) -> None:
        post = event.data.post
        if post.channel_id == channel_id:
            print("New post:", post.id)

    async with MattermostWebSocketClient(
        base_url=os.environ["MM_URL"], token=os.environ["MM_TOKEN"]
    ) as socket:
        await dispatcher.start(socket)


if __name__ == "__main__":
    asyncio.run(main())
```

## Reply to an echo command

Send !echo hello in MM_CHANNEL_ID from another account. The bot skips text containing @. Press Ctrl+C to stop.

```python
import asyncio
import os

from matteraio import (
    MattermostClient,
    MattermostEventDispatcher,
    MattermostWebSocketClient,
    PostedEvent,
)


async def main() -> None:
    url = os.environ["MM_URL"]
    token = os.environ["MM_TOKEN"]
    channel_id = os.environ["MM_CHANNEL_ID"]
    dispatcher = MattermostEventDispatcher()

    async with MattermostClient(base_url=url, token=token) as client:
        bot = await client.init_session()

        @dispatcher.on(PostedEvent)
        async def on_posted(event: PostedEvent) -> None:
            post = event.data.post
            if post.channel_id != channel_id or not post.user_id or post.user_id == bot.user_id:
                return
            prefix = "!echo "
            if not post.message.startswith(prefix):
                return
            reply = post.message.removeprefix(prefix).strip()
            if not reply or "@" in reply:
                return
            await client.posts.create(
                channel_id=channel_id, root_id=post.root_id or post.id, message=reply
            )

        async with MattermostWebSocketClient(base_url=url, token=token) as socket:
            await dispatcher.start(socket)


if __name__ == "__main__":
    asyncio.run(main())
```
