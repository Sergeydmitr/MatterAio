# Реакции

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.reactions.add(...)` | `POST /reactions` | Добавить реакцию к сообщению. |
| `client.reactions.remove(user_id, post_id, emoji_name)` | `DELETE /users/{user_id}/posts/{post_id}/reactions/{emoji_name}` | Удалить реакцию пользователя. |
| `client.reactions.list(post_id)` | `GET /posts/{post_id}/reactions` | Получить список реакций на сообщение. |

## Возвращаемые данные

Метод `add(...)` возвращает `Reaction`, а `list(post_id)` — `list[Reaction]`. После удаления последней реакции сервер может вернуть JSON `null`. MatterAio преобразует его в пустой список.

| Поле | Тип | Описание |
| --- | --- | --- |
| `user_id` | `str` | Пользователь, оставивший реакцию. |
| `post_id` | `str` | Сообщение, к которому добавлена реакция. |
| `emoji_name` | `str` | Имя эмодзи Mattermost без двоеточий. |
| `create_at` | `int or None` | Время создания в миллисекундах. |

Метод `remove(...)` возвращает `StatusOK` с полем `status`.

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as client:
        me = await client.users.me()
        reaction = await client.reactions.add(
            user_id=me.id,
            post_id="post-id",
            emoji_name="white_check_mark",
        )
        reactions = await client.reactions.list(reaction.post_id)
        await client.reactions.remove(me.id, reaction.post_id, reaction.emoji_name)

        print([item.emoji_name for item in reactions])
```
