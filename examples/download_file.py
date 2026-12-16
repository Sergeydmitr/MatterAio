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
