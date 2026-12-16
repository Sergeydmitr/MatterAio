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
