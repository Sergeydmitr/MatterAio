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
