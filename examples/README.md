# MatterAio examples

Each script runs independently with Python 3.11+ and MatterAio. Start with a bot
that has access to a test channel. Run the following in Bash from the repository root.

```bash
uv sync --locked
export MM_URL="https://chat.example.org"
read -rsp "Mattermost bot token: " MM_TOKEN && echo
export MM_TOKEN
uv run --locked python examples/error_handling.py
```

Replace the URL with your server's final HTTPS address. A successful check prints
the bot username. If you already installed MatterAio, you can run each script with
`python examples/<name>.py` instead. Keep the token out of source control.

## Send a message and read its thread

Use the channel ID from Mattermost, not the channel name. The first script publishes
a message. Copy the printed post ID into the next command.

```bash
export MM_CHANNEL_ID="your-channel-id"
uv run --locked python examples/send_message.py
export MM_POST_ID="your-post-id"
uv run --locked python examples/read_thread.py
```

## Choose a script

All scripts require `MM_URL` and `MM_TOKEN`. Set the extra variables in the same shell.

| Script | Extra variables | What happens |
| --- | --- | --- |
| [error_handling.py](error_handling.py) | None | Check the bot session and handle authentication, rate limit, API and transport errors. |
| [send_message.py](send_message.py) | `MM_CHANNEL_ID` | Publish a greeting and print the post ID. |
| [read_thread.py](read_thread.py) | `MM_POST_ID` | Print the returned posts in chronological order, including their text. |
| [async_pagination.py](async_pagination.py) | `MM_CHANNEL_ID` | Read up to 25 post IDs and timestamps in pages of 10. |
| [search_users.py](search_users.py) | `MM_QUERY` | Search for up to 10 users, for example with `MM_QUERY=alice`. |
| [add_reaction.py](add_reaction.py) | `MM_POST_ID` | Add a thumbs-up reaction as the bot. |
| [upload_file.py](upload_file.py) | `MM_CHANNEL_ID` | Generate a small text attachment, upload it and publish a post with it. |
| [download_file.py](download_file.py) | `MM_FILE_ID`, `MM_OUTPUT` | Save a small file to a new local path without overwriting an existing file. |
| [listen_events.py](listen_events.py) | `MM_CHANNEL_ID` | Print new post IDs in the selected channel. |
| [echo_bot.py](echo_bot.py) | `MM_CHANNEL_ID` | Reply in a thread to `!echo hello`. Input containing `@` is skipped to avoid repeating mentions. |
| [command_bot.py](command_bot.py) | `MM_CHANNEL_ID` | Reply in a thread to `!ping` or `!help`. |

For a download, use the file ID printed by the upload script and set
`MM_OUTPUT=./hello.txt` with `export`. The client buffers the file in memory.

## Try a WebSocket bot

```bash
uv run --locked python examples/command_bot.py
```

From another account, send `!ping` in the selected channel. Look for `pong` in
the thread. Both bots ignore their own posts and other channels. The listener and
bots run until interrupted with Ctrl+C or disconnected. Use `unset MM_TOKEN`
when finished.
