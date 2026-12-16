# Send your first post

Use Python 3.11 or later and a Mattermost bot that can post in a test channel.
See the [server compatibility matrix](compatibility.md) for version details.

## Install MatterAio

=== "pip"

    ```bash
    python -m pip install matteraio
    ```

=== "uv"

    ```bash
    uv add matteraio
    ```

=== "Poetry"

    ```bash
    poetry add matteraio
    ```

## Configure the bot

In Bash, replace the server URL and channel ID below. Use the final HTTPS URL
because the REST client rejects redirects. Enter your bot token at the prompt.

```bash
export MM_URL="https://chat.example.org"
export MM_CHANNEL_ID="your-channel-id"
read -rsp "Mattermost bot token: " MM_TOKEN && echo
export MM_TOKEN
```

Keep your token out of source control. Use a secret manager for deployed bots.

## Publish a greeting

Save this as `send_message.py`. Each run creates one post in the selected channel.

```python
--8<-- "send_message.py"
```

Run it in the same shell with your project environment active.

```bash
python send_message.py
```

With uv, use `uv run python send_message.py`. With Poetry, use
`poetry run python send_message.py`. Look for **Hello from MatterAio!** in the
channel and the post ID in your terminal.

## Next steps

- Save the ID as `MM_POST_ID` to [read the thread](examples.md#thread).
- If the request fails, [check authentication and handle errors](examples.md#errors).
- Keep the same environment to [build a bot](bot.md). Run `unset MM_TOKEN` when done.
