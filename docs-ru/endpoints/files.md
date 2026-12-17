# Файлы

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.files.info(file_id)` | `GET /files/{file_id}/info` | Получить метаданные файла. |
| `client.files.download(file_id)` | `GET /files/{file_id}` | Скачать содержимое в виде байтов. |
| `client.files.upload(...)` | `POST /files` | Загрузить файл через multipart/form-data. Передайте полученные ID в `client.posts.create(...)`. |

## Возвращаемые данные

Метод `info(file_id)` возвращает `FileInfo`, а `upload(...)` — `FileUploadResponse`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `id` | `str` | ID файла в Mattermost. |
| `user_id` | `str or None` | ID загрузившего пользователя. |
| `channel_id` | `str or None` | ID связанного канала. |
| `post_id` | `str or None` | ID сообщения после прикрепления файла. |
| `name` | `str` | Исходное имя файла. |
| `extension` | `str or None` | Расширение файла. |
| `size` | `int or None` | Размер в байтах. |
| `mime_type` | `str or None` | MIME-тип. |
| `width` | `int or None` | Ширина изображения, если применимо. |
| `height` | `int or None` | Высота изображения, если применимо. |
| `has_preview_image` | `bool or None` | Создал ли Mattermost миниатюру. |

Поля `FileUploadResponse`

| Поле | Тип | Описание |
| --- | --- | --- |
| `file_infos` | `list[FileInfo]` | Метаданные загруженных файлов. |
| `client_ids` | `list[str]` | Идентификаторы клиентов, которые вернул Mattermost. |

Метод `download(file_id)` возвращает исходные данные типа `bytes`.

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as client:
        channel = await client.channels.get("channel-id")

        upload = await client.files.upload(
            channel_id=channel.id,
            filename="deploy-log.txt",
            content=b"deploy completed\n",
            content_type="text/plain",
        )
        file_id = upload.file_infos[0].id

        await client.posts.create(
            channel_id=channel.id,
            message="Deploy log attached.",
            file_ids=[file_id],
        )

        info = await client.files.info(file_id)
        content = await client.files.download(file_id)

        print(info.name, len(content))
```
