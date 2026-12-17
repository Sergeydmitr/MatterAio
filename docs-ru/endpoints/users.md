# Пользователи и аутентификация

[Справочник API](../endpoints.md)

| Метод SDK | Запрос Mattermost | Описание |
| --- | --- | --- |
| `client.users.login(...)` | `POST /users/login` | Войти по электронной почте, имени пользователя или LDAP ID. Если клиент создан без токена, он сохранит полученный токен сессии. |
| `client.users.me()` | `GET /users/me` | Получить текущего пользователя. |
| `client.users.get(user_id)` | `GET /users/{user_id}` | Получить пользователя по ID. Mattermost также принимает `me`. |
| `client.users.get_by_username(username)` | `GET /users/username/{username}` | Найти по имени пользователя. |
| `client.users.get_by_email(email)` | `GET /users/email/{email}` | Найти по адресу электронной почты. |
| `client.users.search(term, ...)` | `POST /users/search` | Искать по имени, логину, псевдониму или почте с необязательными фильтрами по команде и каналу. |

## Возвращаемые данные

Метод `client.users.login(...)` возвращает `LoginResponse`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `user` | `User` | Авторизованный пользователь Mattermost. |
| `token` | `str` | Токен сессии из заголовка ответа `Token`. Клиент сохраняет его для последующих запросов. |

Методы получения пользователя возвращают `User`, а `client.users.search(...)` — `list[User]`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `id` | `str` | ID пользователя Mattermost. |
| `username` | `str` | Имя пользователя Mattermost. |
| `email` | `str or None` | Адрес электронной почты, если сервер его передал. |

## Примеры

```python
from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(base_url="https://mattermost.example.com") as client:
        login = await client.users.login(
            login_id="bot@example.com",
            password="correct-horse-battery-staple",
        )
        print(login.user.id, login.token)

        me = await client.users.me()
        user = await client.users.get_by_username("alice")
        matches = await client.users.search("ali", team_id="team-id", limit=10)

        print(me.username, user.email, [item.username for item in matches])
```
