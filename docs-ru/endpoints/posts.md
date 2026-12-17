# Сообщения

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.posts.get(post_id, ...)` | `GET /posts/{post_id}` | Получить сообщение по ID. |
| `client.posts.create(...)` | `POST /posts` | Создать сообщение в канале. Для ответа в обсуждении укажите `root_id`, для вложений — `file_ids`. |
| `client.posts.update(post_id, ...)` | `PUT /posts/{post_id}` | Заменить редактируемое содержимое сообщения. |
| `client.posts.patch(post_id, ...)` | `PUT /posts/{post_id}/patch` | Изменить только переданные поля. |
| `client.posts.delete(post_id)` | `DELETE /posts/{post_id}` | Пометить сообщение удалённым. |
| `client.posts.thread(post_id, ...)` | `GET /posts/{post_id}/thread` | Получить обсуждение сообщения. |
| `client.posts.list(channel_id, ...)` | `GET /channels/{channel_id}/posts` | Получить историю канала. |
| `client.posts.iter_channel(channel_id, ...)` | `GET /channels/{channel_id}/posts` | Перебрать сообщения постранично. |
| `client.posts.search(team_id, terms, ...)` | `POST /teams/{team_id}/posts/search` | Найти сообщения в команде с помощью синтаксиса поиска Mattermost. |
| `client.posts.pin(post_id)` | `POST /posts/{post_id}/pin` | Закрепить сообщение в канале. |
| `client.posts.unpin(post_id)` | `POST /posts/{post_id}/unpin` | Открепить сообщение. |
| `client.posts.get_by_ids(post_ids)` | `POST /posts/ids` | Получить сообщения по списку ID. |
| `client.posts.files_info(post_id, ...)` | `GET /posts/{post_id}/files/info` | Получить метаданные вложений. |

## Пагинация в обсуждениях

В `posts.thread()` вместе с `from_post` передайте ненулевой `from_create_at`. Выберите один параметр времени — `from_create_at` или `from_update_at`. Направление может быть `up` или `down`. С `updates_only=True` задайте ненулевой `from_update_at` и опустите направление или выберите `down`. Недопустимые сочетания вызывают `ValueError` до отправки запроса.

В `posts.list()` используйте либо `before`, либо `after`. Если указать оба, проверенные серверы отдают приоритет `after`.

MatterAio передаёт `type` серверу. Версии 10.11.26, 11.7.16 и 12.1.1 вместе с сообщениями запрошенного пользовательского типа возвращали и обычные. Не полагайтесь на этот фильтр для исключения других типов. SDK сохраняет серверную пагинацию.

## Возвращаемые данные

Получение, создание, замена, частичное обновление и пакетное получение возвращают `Post` или `list[Post]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `id` | `str` | ID сообщения в Mattermost. |
| `channel_id` | `str` | Канал сообщения. |
| `message` | `str` | Текст в формате Markdown. |
| `user_id` | `str or None` | ID автора, если сервер его вернул. |
| `root_id` | `str or None` | ID корневого сообщения обсуждения. |
| `file_ids` | `list[str]` | Идентификаторы вложений. |
| `create_at` | `int or None` | Время создания в миллисекундах. |
| `update_at` | `int or None` | Время последнего изменения в миллисекундах. |
| `delete_at` | `int or None` | Время удаления в миллисекундах. |
| `is_pinned` | `bool or None` | Закреплено ли сообщение. |
| `has_reactions` | `bool or None` | Есть ли реакции. |

Методы `thread(...)`, `list(...)` и получение закреплённых сообщений возвращают `PostList`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `order` | `list[str]` | Идентификаторы в порядке отображения. |
| `posts` | `dict[str, Post]` | Словарь сообщений по ID. |
| `next_post_id` | `str or None` | Указатель на следующее сообщение. |
| `prev_post_id` | `str or None` | Указатель на предыдущее сообщение. |
| `has_next` | `bool or None` | Доступны ли ещё сообщения. |

Метод `search(...)` возвращает `PostSearchResponse` со всеми полями `PostList` и полем `matches` типа `dict[str, list[str]]`. Если поле отсутствует или равно `null`, клиент возвращает пустой словарь. Метод `files_info(...)` возвращает `list[FileInfo]`. Методы `delete(...)`, `pin(...)` и `unpin(...)` возвращают `StatusOK` с полем `status`.

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as client:
        team = await client.teams.get_by_name("engineering")
        channel = await client.channels.get_by_name(team.id, "town-square")

        post = await client.posts.create(
            channel_id=channel.id,
            message="Deploy finished.",
        )
        reply = await client.posts.create(
            channel_id=channel.id,
            root_id=post.id,
            message="Smoke tests passed.",
        )

        history = await client.posts.list(channel.id, page=0, per_page=20)
        messages = [post.message async for post in client.posts.iter_channel(channel.id)]
        thread = await client.posts.thread(post.id, per_page=20)
        search = await client.posts.search(team.id, "deploy", per_page=10)
        fetched = await client.posts.get_by_ids([post.id, reply.id])

        await client.posts.pin(post.id)

        print(history.order, messages, thread.posts[post.id].message, search.matches, len(fetched))
```
