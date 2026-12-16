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
