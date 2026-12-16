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
