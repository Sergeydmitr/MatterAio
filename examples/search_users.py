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
