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
