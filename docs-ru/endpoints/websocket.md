# WebSocket

[Справочник API](../endpoints.md)

Клиент `MattermostWebSocketClient` подключается к `/api/v4/websocket`.

| Метод SDK | Описание |
| --- | --- |
| `async with MattermostWebSocketClient(...) as client` | Открыть соединение и закрыть его при выходе. |
| `client.is_connected` | Проверить, открыто ли соединение. |
| `client.close_code` / `client.close_reason` | Получить сведения о последнем закрытии. |
| `await client.connect()` | Открыть соединение. |
| `await client.reconnect()` | Повторить подключение с увеличением задержки и при необходимости снова пройти аутентификацию. |
| `await client.aclose()` | Закрыть соединение. |
| `await client.authenticate()` | Отправить запрос аутентификации Mattermost. |
| `await client.send_command(action, data=None)` | Отправить команду и получить её порядковый номер. |
| `await client.ping(data=None)` | Отправить ping и измерить задержку до pong. |
| `await client.receive_json(timeout=None)` | Получить декодированный объект JSON. |
| `await client.receive_message(timeout=None)` | Получить универсальное сообщение `WebSocketMessage`. |
| `await client.receive_event(timeout=None)` | Получить типизированное событие или универсальное сообщение для неизвестного типа. |

Типизированные события включают `hello`, `posted` и `status_change`.

При перенаправлении WebSocket схема, хост и фактический порт должны оставаться прежними. Если прокси меняет адрес сервера, укажите конечный URL. Метод `reconnect()` повторяет попытку при временных сетевых ошибках и HTTP 408, 429, 500, 502, 503 и 504. Некорректный URI, ошибка проверки сертификата и HTTP 401 или 403 сразу прерывают подключение.

## Возвращаемые данные

Метод `receive_json(...)` возвращает декодированные данные типа `dict[str, object]`, а `receive_message(...)` — `WebSocketMessage`.

| Поле | Тип | Описание |
| --- | --- | --- |
| `event` | `str or None` | Имя события сервера. |
| `data` | `dict[str, object]` | Исходные данные события или ответа. |
| `broadcast` | `WebSocketBroadcast or None` | Метаданные маршрутизации, если есть. |
| `seq` | `int or None` | Порядковый номер от Mattermost. |
| `status` | `str or None` | Статус ответа на команду. |
| `seq_reply` | `int or None` | Номер команды, на которую получен ответ. |
| `error` | `WebSocketReplyError or None` | Структурированные сведения об ошибке для ответа `FAIL`. |

Метод `receive_event(...)` возвращает типизированное событие для поддерживаемых имён, иначе — `WebSocketMessage`.

| Класс события | `event` | Поля данных |
| --- | --- | --- |
| `HelloEvent` | `hello` | Необязательные `connection_id`, `server_version` |
| `PostedEvent` | `posted` | `post`, `mentions`, `channel_display_name`, `channel_name`, `channel_type`, `sender_name`, `set_online`, `team_id` |
| `StatusChangeEvent` | `status_change` | `status`, `user_id` |

Методы `send_command(...)` и `authenticate(...)` возвращают номер команды типа `int`, а `ping(...)` — задержку типа `float`.

Ошибки JSON, схемы сообщения или данных типизированного события вызывают `WebSocketProtocolError`.

## Примеры

```python
from matteraio import MattermostWebSocketClient, PostedEvent


async def main() -> None:
    async with MattermostWebSocketClient(
        base_url="https://mattermost.example.com",
        token="YOUR_BOT_TOKEN",
    ) as websocket:
        await websocket.authenticate()
        await websocket.send_command("user_typing", {"channel_id": "channel-id"})

        event = await websocket.receive_event(timeout=30)
        if isinstance(event, PostedEvent):
            print(event.data.post.id, event.data.post.message)
```

## Обработчики событий

Классы `MattermostEventRouter` и `MattermostEventDispatcher` позволяют назначать обработчики входящих событий с помощью декораторов.

```python
from matteraio import MattermostEventDispatcher, MattermostEventRouter, PostedEvent

posts = MattermostEventRouter(name="posts")


@posts.on(PostedEvent)
async def on_typed_post(event: PostedEvent) -> None:
    print(event.data.post.id)


@posts.event("posted")
async def on_named_post(event: PostedEvent) -> None:
    print(event.data.post.message)


dispatcher = MattermostEventDispatcher()
dispatcher.include_router(posts)
```

| Метод SDK | Описание |
| --- | --- |
| `router.on(selector, *filters)` | Зарегистрировать асинхронный обработчик по классу или имени события. Значение `None` означает все сообщения. |
| `router.event(selector, *filters)` | Псевдоним `router.on(...)`. |
| `router.register(callback, selector=..., filters=...)` | Зарегистрировать обработчик без декоратора. |
| `router.include_router(router)` | Добавить дочерний маршрутизатор. Прямые и косвенные циклы запрещены. |
| `router.dispatch(event)` | Обработать уже полученное событие и вернуть число вызванных обработчиков. |
| `dispatcher.feed_event(event)` | Другой способ запустить обработку одного события. |
| `dispatcher.dispatch_next(client, timeout=None)` | Прочитать одно событие из `MattermostWebSocketClient` и передать его обработчикам. |
| `dispatcher.start(client, authenticate=True, timeout=None)` | При необходимости подключиться, по выбору пройти аутентификацию и обрабатывать события до отмены или отключения. |

При завершении, в том числе при отмене, `dispatcher.start()` закрывает соединение, которое открыл сам. Если клиент уже был подключён, соединение закрывает вызывающий код.
