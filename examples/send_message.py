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
