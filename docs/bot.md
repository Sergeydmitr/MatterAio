# Build a command bot

Start with the [quickstart environment](quickstart.md#configure-the-bot).
The bot needs permission to read and post in the selected channel.

## Handle posted events

Save this as `command_bot.py`. The REST client looks up the bot's user ID once.
The handler uses it to ignore the bot's own replies. It filters by channel
before checking the command.

```python
--8<-- "command_bot.py"
```

## Test the conversation

1. Run `python command_bot.py` in your activated environment.
2. Send `!ping` from another account in the test channel.
3. Open the thread to find `pong`. Send `!help` in that thread to see available commands.
4. Press Ctrl+C to stop the script.

For a reply, `post.root_id` identifies the original thread. For a top-level
message, the bot uses `post.id` to start a new thread.

If the connection drops, restart the example. For a long-running service,
review the [WebSocket lifecycle and reconnect API](endpoints/websocket.md).
