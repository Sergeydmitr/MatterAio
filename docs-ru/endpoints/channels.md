# Каналы

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.channels.get(channel_id)` | `GET /channels/{channel_id}` | Получить канал по ID. |
| `client.channels.get_by_name(team_id, channel_name)` | `GET /teams/{team_id}/channels/name/{channel_name}` | Найти канал по имени в команде. |
| `client.channels.create(...)` | `POST /channels` | Создать открытый или закрытый канал. |
| `client.channels.list(team_id, ...)` | `GET /teams/{team_id}/channels` | Получить список каналов команды. |
| `client.channels.iter_all(team_id, ...)` | `GET /teams/{team_id}/channels` | Перебрать каналы команды постранично. |
| `client.channels.update(channel_id, ...)` | `PUT /channels/{channel_id}` | Заменить редактируемые поля канала. |
| `client.channels.patch(channel_id, ...)` | `PUT /channels/{channel_id}/patch` | Изменить только переданные поля. |
| `client.channels.delete(channel_id, permanent=False)` | `DELETE /channels/{channel_id}` | По умолчанию архивировать канал. |
| `client.channels.restore(channel_id)` | `POST /channels/{channel_id}/restore` | Восстановить канал из архива. |
| `client.channels.archive(channel_id, ...)` | `DELETE /channels/{channel_id}` | Псевдоним `delete(...)`. |
| `client.channels.unarchive(channel_id)` | `POST /channels/{channel_id}/restore` | Псевдоним `restore(...)`. |
| `client.channels.list_members(channel_id, ...)` | `GET /channels/{channel_id}/members` | Получить список участников. |
| `client.channels.iter_members(channel_id, ...)` | `GET /channels/{channel_id}/members` | Перебрать участников канала постранично. |
| `client.channels.add_member(channel_id, user_id, ...)` | `POST /channels/{channel_id}/members` | Добавить пользователя в канал. |
| `client.channels.remove_member(channel_id, user_id)` | `DELETE /channels/{channel_id}/members/{user_id}` | Удалить пользователя из канала. |
| `client.channels.join(channel_id, user_id, ...)` | `POST /channels/{channel_id}/members` | Псевдоним `add_member(...)`. |
| `client.channels.leave(channel_id, user_id)` | `DELETE /channels/{channel_id}/members/{user_id}` | Псевдоним `remove_member(...)`. |
| `client.channels.create_direct(user_id, other_user_id)` | `POST /channels/direct` | Создать или получить личный чат. |
| `client.channels.create_group(user_ids)` | `POST /channels/group` | Создать или получить групповой чат для 3–8 пользователей. |
| `client.channels.search(team_id, term)` | `POST /teams/{team_id}/channels/search` | Найти открытые каналы команды. |
| `client.channels.search_all(term, ...)` | `POST /channels/search` | Найти открытые и закрытые каналы в разных командах. |
| `client.channels.search_group(term)` | `POST /channels/group/search` | Найти групповые чаты по имени пользователя. |
| `client.channels.stats(channel_id)` | `GET /channels/{channel_id}/stats` | Получить статистику канала. |
| `client.channels.unread(user_id, channel_id)` | `GET /users/{user_id}/channels/{channel_id}/unread` | Узнать число непрочитанных сообщений и упоминаний. |
| `client.channels.pinned_posts(channel_id)` | `GET /channels/{channel_id}/pinned` | Получить закреплённые сообщения. |

## Возвращаемые данные

Методы получения, поиска, создания, изменения и восстановления каналов, включая личные и групповые чаты, возвращают `Channel` или `list[Channel]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `id` | `str` | ID канала Mattermost. |
| `team_id` | `str or None` | ID команды. В личных и групповых чатах может отсутствовать. |
| `name` | `str` | Имя канала для URL. |
| `display_name` | `str` | Отображаемое имя канала. |
| `type` | `str` | Тип канала, например `O`, `P`, `D` или `G`. |
| `purpose` | `str or None` | Назначение канала. |
| `header` | `str or None` | Заголовок канала. |
| `total_msg_count` | `int or None` | Общее число сообщений, если сервер его вернул. |

Методы работы с участниками возвращают `ChannelMember` или `list[ChannelMember]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `channel_id` | `str` | ID канала. |
| `user_id` | `str` | ID пользователя. |
| `roles` | `str` | Роли в канале через пробел. |
| `last_viewed_at` | `int or None` | Время последнего просмотра в миллисекундах. |
| `msg_count` | `int or None` | Число сообщений, видимых участнику. |
| `mention_count` | `int or None` | Число упоминаний участника. |
| `notify_props` | `dict[str, str] or None` | Настройки уведомлений. |
| `last_update_at` | `int or None` | Время последнего изменения участия в миллисекундах. |
| `scheme_guest` | `bool or None` | Определяет ли схема права гостя. |
| `scheme_user` | `bool or None` | Определяет ли схема права пользователя. |
| `scheme_admin` | `bool or None` | Определяет ли схема права администратора. |
| `explicit_roles` | `str or None` | Явно заданные роли, если сервер их вернул. |

Другие типы результатов

| Метод SDK | Тип результата | Примечания |
| --- | --- | --- |
| `delete(...)`, `archive(...)`, `remove_member(...)`, `leave(...)` | `StatusOK` | Содержит поле `status`. |
| `stats(channel_id)` | `ChannelStats` | Поля `channel_id` и `member_count`. |
| `unread(user_id, channel_id)` | `ChannelUnread` | Поля `team_id`, `channel_id`, `msg_count`, `mention_count` и `last_viewed_at`. |
| `pinned_posts(channel_id)` | `PostList` | Порядок задан в `order`, сообщения хранятся в `posts` по ID. |

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as client:
        team = await client.teams.get_by_name("engineering")

        channel = await client.channels.create(
            team_id=team.id,
            name="deployments",
            display_name="Deployments",
            type="O",
            purpose="Release and deploy coordination",
        )
        same_channel = await client.channels.get_by_name(team.id, "deployments")
        channels = await client.channels.list(team.id, page=0, per_page=20)
        channel_names = [
            channel.name async for channel in client.channels.iter_all(team.id, per_page=100)
        ]

        member = await client.channels.add_member(channel.id, "user-id")
        stats = await client.channels.stats(channel.id)
        unread = await client.channels.unread(member.user_id, channel.id)
        pinned = await client.channels.pinned_posts(same_channel.id)

        print(len(channels), channel_names, stats.member_count, unread.mention_count, pinned.order)
```
