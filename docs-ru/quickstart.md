# Отправьте первое сообщение

Вам понадобятся Python 3.11 или новее и бот Mattermost с правом отправлять сообщения в тестовый канал.
Проверьте версию сервера по [таблице совместимости](compatibility.md).

## Установите MatterAio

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

## Настройте бота {#configure-the-bot}

Подставьте адрес сервера и ID канала в команды Bash ниже. Укажите конечный HTTPS-адрес,
поскольку REST-клиент отклоняет перенаправления. Введите токен бота по запросу.

```bash
export MM_URL="https://chat.example.org"
export MM_CHANNEL_ID="your-channel-id"
read -rsp "Mattermost bot token: " MM_TOKEN && echo
export MM_TOKEN
```

!!! note "Перед запуском"
    При каждом запуске бот публикует настоящее сообщение. Проверьте ID канала.
    Не добавляйте токен в репозиторий. При развёртывании используйте хранилище секретов.

## Опубликуйте приветствие {#publish-a-greeting}

Сохраните код в `send_message.py`. Метод `client.posts.create` вернёт объект типа `Post`.

```python title="send_message.py" hl_lines="11-13"
--8<-- "send_message.py"
```

Запустите скрипт в том же терминале с помощью выбранного выше менеджера пакетов.

=== "pip"

    ```bash
    python send_message.py
    ```

=== "uv"

    ```bash
    uv run python send_message.py
    ```

=== "Poetry"

    ```bash
    poetry run python send_message.py
    ```

В канале появится сообщение **Hello from MatterAio!**,
а в терминале — его ID.

## Что дальше

- Сохраните ID в `MM_POST_ID`, чтобы [прочитать обсуждение](examples.md#thread).
- Если запрос не удался, [проверьте токен и обработайте ошибку](examples.md#errors).
- В этом же окружении можно [создать бота](bot.md). В конце работы выполните `unset MM_TOKEN`.
