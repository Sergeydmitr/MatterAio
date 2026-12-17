---
title: MatterAio
hide:
  - navigation
  - toc
---

<div class="hero" markdown>

<div markdown>

# Matter<span>Aio</span>

**Асинхронный клиент Mattermost для Python**

Отправляйте уведомления о сборках, читайте обсуждения и отвечайте на новые сообщения.
Работайте с REST API v4 и событиями WebSocket через типизированные модели Pydantic.

[Начать](quickstart.md){ .md-button .md-button--primary }
[Справочник API](endpoints.md){ .md-button }

</div>

<div markdown>

```python title="Внутри сессии MattermostClient"
post = await client.posts.create(
    channel_id=channel_id,
    message="Build passed!",
)
print(post.id)
```

[Запустить полный пример →](quickstart.md#publish-a-greeting)

</div>

</div>

## Установка для Python 3.11 и новее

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

## Что вы хотите сделать?

<div class="grid cards" markdown>

-   :material-robot-outline: **Создать бота**

    ---

    Обрабатывайте команду `!ping`, пропускайте собственные сообщения бота и отвечайте в том же обсуждении.

    [Создать бота →](bot.md)

-   :material-history: **Прочитать историю канала**

    ---

    Получайте по десять сообщений за запрос и завершите цикл `async for` после 25 результатов.

    [Попробовать пагинацию →](examples.md#pagination)

-   :material-paperclip: **Прикрепить файл**

    ---

    Загрузите текстовый файл, прикрепите его к сообщению и скачайте по ID.

    [Перейти к файлам →](examples.md#upload)

</div>

[Совместимость с сервером](compatibility.md) · [PyPI](https://pypi.org/project/matteraio/) ·
[Сообщить о проблеме](https://github.com/Sergeydmitr/MatterAio/issues) ·
[Русский README](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ru.md)

## ИИ-ассистенты

Найдите нужный метод в [указателе Markdown](https://sergeydmitr.github.io/MatterAio/llms.txt) или
[скачайте полное руководство](https://sergeydmitr.github.io/MatterAio/llms-full.txt) со всеми 11 примерами на Python. Оба файла на английском языке.
