# Команды

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.teams.get(team_id)` | `GET /teams/{team_id}` | Получить команду по ID. |
| `client.teams.get_by_name(name)` | `GET /teams/name/{name}` | Найти команду по имени из URL. |
| `client.teams.list(...)` | `GET /teams` | Получить доступные пользователю команды. |
| `client.teams.iter_all(...)` | `GET /teams` | Перебрать доступные команды постранично. |
| `client.teams.search(term, ...)` | `POST /teams/search` | Найти команды по имени или отображаемому названию. |
| `client.teams.create(...)` | `POST /teams` | Создать команду. Задайте `type="O"` для открытой команды или `type="I"` для входа по приглашению. |
| `client.teams.update(team_id, ...)` | `PUT /teams/{team_id}` | Заменить редактируемые данные команды. |
| `client.teams.patch(team_id, ...)` | `PUT /teams/{team_id}/patch` | Изменить переданные поля. |
| `client.teams.delete(team_id, permanent=False)` | `DELETE /teams/{team_id}` | По умолчанию пометить команду удалённой. |
| `client.teams.restore(team_id)` | `POST /teams/{team_id}/restore` | Восстановить команду после мягкого удаления. |
| `client.teams.list_members(team_id, ...)` | `GET /teams/{team_id}/members` | Получить список участников. |
| `client.teams.iter_members(team_id, ...)` | `GET /teams/{team_id}/members` | Перебрать участников постранично. |
| `client.teams.add_member(team_id, user_id)` | `POST /teams/{team_id}/members` | Добавить пользователя в команду. |
| `client.teams.get_member(team_id, user_id)` | `GET /teams/{team_id}/members/{user_id}` | Получить участника и его роли. |
| `client.teams.remove_member(team_id, user_id)` | `DELETE /teams/{team_id}/members/{user_id}` | Удалить пользователя из команды. |
| `client.teams.update_member_roles(team_id, user_id, roles)` | `PUT /teams/{team_id}/members/{user_id}/roles` | Заменить роли в команде, например на `team_user team_admin`. |

## Возвращаемые данные

Получение, поиск, создание, изменение и восстановление команд возвращают `Team` или `list[Team]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `id` | `str` | ID команды в Mattermost. |
| `name` | `str` | Имя команды для URL. |
| `display_name` | `str` | Отображаемое имя команды. |
| `type` | `str` | Обычно `O` для открытой команды или `I` для входа по приглашению. |
| `description` | `str or None` | Описание команды, если задано. |
| `company_name` | `str or None` | Название компании, если задано. |
| `allowed_domains` | `str or None` | Разрешённые домены регистрации. |
| `invite_id` | `str or None` | ID приглашения при наличии. |
| `allow_open_invite` | `bool or None` | Разрешены ли открытые приглашения. |

Методы работы с участниками возвращают `TeamMember` или `list[TeamMember]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `team_id` | `str` | ID команды. |
| `user_id` | `str` | ID пользователя. |
| `roles` | `str` | Роли в команде через пробел. |
| `delete_at` | `int or None` | Время удаления в миллисекундах, если участник удалён. |
| `scheme_user` | `bool or None` | Получает ли участник права пользователя по схеме. |
| `scheme_admin` | `bool or None` | Получает ли участник права администратора по схеме. |
| `explicit_roles` | `str or None` | Явно назначенные роли, если сервер их вернул. |

Методы `delete(...)`, `remove_member(...)` и `update_member_roles(...)` возвращают `StatusOK` с полем `status`.

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as client:
        team = await client.teams.get_by_name("engineering")
        teams = await client.teams.list(page=0, per_page=20)
        team_names = [team.name async for team in client.teams.iter_all(per_page=100)]

        created = await client.teams.create(
            name="platform",
            display_name="Platform",
            type="O",
        )
        patched = await client.teams.patch(created.id, description="Platform team")

        member = await client.teams.add_member(patched.id, "user-id")
        await client.teams.update_member_roles(patched.id, member.user_id, "team_user team_admin")

        print(team.display_name, len(teams), team_names, member.roles)
```
