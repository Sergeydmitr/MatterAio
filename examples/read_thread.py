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
