---
title: MatterAio
hide:
  - navigation
  - toc
---

<div class="hero" markdown>

# Matter<span>Aio</span>

**Async Python client for Mattermost**

Send build notifications, read channel history and respond to messages in real time.
Use the Mattermost REST API v4 and WebSocket events with typed Pydantic models.

[Send your first post](quickstart.md){ .md-button .md-button--primary }
[Explore the API](endpoints.md){ .md-button }

</div>

## Install with Python 3.11+

```bash
python -m pip install matteraio
```

<div class="grid cards" markdown>

-   **Build a bot**

    ---

    Listen for `!ping` and reply in the same thread with a WebSocket event handler.

    [Build a command bot →](bot.md)

-   **Read channel history**

    ---

    Iterate over posts with `async for` and stop after 25 results.

    [Try async pagination →](examples.md#pagination)

-   **Share a file**

    ---

    Upload a text file, attach it to a new post and download it by ID.

    [Work with files →](examples.md#upload)

-   **Check compatibility**

    ---

    Review supported Mattermost versions and differences between server releases.

    [See the server matrix →](compatibility.md)

</div>

[PyPI](https://pypi.org/project/matteraio/) ·
[Report an issue](https://github.com/Sergeydmitr/MatterAio/issues) ·
[Русский README](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md)
