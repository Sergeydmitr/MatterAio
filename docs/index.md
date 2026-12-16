---
title: MatterAio
hide:
  - navigation
  - toc
---

<div class="hero" markdown>

<div markdown>

# Matter<span>Aio</span>

**Async Python client for Mattermost**

Send a build notification, follow a thread or reply to a message as it arrives.
Use REST API v4 and WebSocket events with typed Pydantic models.

[Get started](quickstart.md){ .md-button .md-button--primary }
[API reference](endpoints.md){ .md-button }

</div>

<div markdown>

```python title="Inside a MattermostClient session"
post = await client.posts.create(
    channel_id=channel_id,
    message="Build passed!",
)
print(post.id)
```

[Run the full example →](quickstart.md#publish-a-greeting)

</div>

</div>

## Install with Python 3.11+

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

## What do you want to build?

<div class="grid cards" markdown>

-   :material-robot-outline: **A command bot**

    ---

    Listen for `!ping`, ignore the bot’s own messages and reply in the original thread.

    [Build a bot →](bot.md)

-   :material-history: **A channel history reader**

    ---

    Fetch posts in pages of ten and stop after 25 results with `async for`.

    [Try async pagination →](examples.md#pagination)

-   :material-paperclip: **A file integration**

    ---

    Upload a text file, attach it to a new post and download it by ID.

    [Work with files →](examples.md#upload)

</div>

[Server compatibility](compatibility.md) · [PyPI](https://pypi.org/project/matteraio/) ·
[Report an issue](https://github.com/Sergeydmitr/MatterAio/issues) ·
[Русский README](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md)

## AI assistants

Use the [Markdown index](https://sergeydmitr.github.io/MatterAio/llms.txt) to find a specific API or
[download the complete guide](https://sergeydmitr.github.io/MatterAio/llms-full.txt) with all 11 Python examples.
