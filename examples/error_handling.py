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
