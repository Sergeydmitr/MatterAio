![MatterAio](https://raw.githubusercontent.com/Sergeydmitr/MatterAio/main/.github/assets/banner.png)

# MatterAio

[English](https://github.com/Sergeydmitr/MatterAio/blob/main/README.md) · Русский · [Deutsch](https://github.com/Sergeydmitr/MatterAio/blob/main/README.de.md) · [Français](https://github.com/Sergeydmitr/MatterAio/blob/main/README.fr.md) · [日本語](https://github.com/Sergeydmitr/MatterAio/blob/main/README.ja.md) · [简体中文](https://github.com/Sergeydmitr/MatterAio/blob/main/README.zh-CN.md)

[Документация](https://sergeydmitr.github.io/MatterAio/ru/) · [Справочник API](https://sergeydmitr.github.io/MatterAio/ru/endpoints/) · [История изменений](https://github.com/Sergeydmitr/MatterAio/blob/main/CHANGELOG.md) · [Примеры](https://github.com/Sergeydmitr/MatterAio/tree/main/examples)

[![PyPI](https://img.shields.io/pypi/v/matteraio)](https://pypi.org/project/matteraio/)
[![Python](https://img.shields.io/pypi/pyversions/matteraio)](https://pypi.org/project/matteraio/)
[![Mattermost 10.11+](https://img.shields.io/badge/Mattermost-10.11%2B-316CF4)](https://sergeydmitr.github.io/MatterAio/ru/compatibility/)
[![CI](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain)
[![Documentation](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/docs.yml?query=branch%3Amain)
[![Package](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml/badge.svg?branch=main)](https://github.com/Sergeydmitr/MatterAio/actions/workflows/package.yml?query=branch%3Amain)
[![Codecov](https://img.shields.io/codecov/c/github/Sergeydmitr/MatterAio/main?logo=codecov)](https://app.codecov.io/gh/Sergeydmitr/MatterAio)
[![License](https://img.shields.io/github/license/Sergeydmitr/MatterAio)](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
[![Загрузки за месяц](https://img.shields.io/pypi/dm/matteraio)](https://pypistats.org/packages/matteraio)
[![Context7 Verified](https://img.shields.io/badge/Context7-Verified-16803c)](https://context7.com/sergeydmitr/matteraio)

MatterAio — асинхронный клиент на Python для REST API v4 и WebSocket-событий Mattermost. С его помощью можно отправлять уведомления о сборках, читать историю каналов и реагировать на новые сообщения. Методы REST возвращают типизированные модели Pydantic.

## Установка

Понадобится Python 3.11 или новее. Для установки последнего релиза с PyPI выберите одну из команд.

```bash
python -m pip install matteraio
uv add matteraio
poetry add matteraio
```

Для установки из ветки 1.2.0 используйте Git и pip.

```bash
python -m pip install "git+https://github.com/Sergeydmitr/MatterAio.git@1.2.0"
```

## Проверка токена бота

Создайте бота в Mattermost и дайте ему доступ к тестовому каналу. В `MM_URL` укажите конечный HTTPS-адрес сервера. Подойдёт и адрес с суффиксом `/api/v4`. REST-клиент отклоняет перенаправления.

Передайте токен бота в `MM_TOKEN` через менеджер секретов или введите его в Bash без сохранения в истории команд.

```bash
export MM_URL="https://chat.example.org"
read -rsp "Mattermost token: " MM_TOKEN && echo
export MM_TOKEN
```

Сохраните код в `bot.py` и запустите `python bot.py`. Скрипт выведет имя бота без отправки сообщений. При выходе из контекстного менеджера HTTP-клиент закроется.

```python
import asyncio
import os

from matteraio import MattermostClient


async def main() -> None:
    async with MattermostClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as client:
        bot = await client.init_session()
        print(f"@{bot.username}")


asyncio.run(main())
```

Для входа по паролю создайте клиент без `token` и вызовите `await client.users.login(login_id=login, password=password)`. При смене учётных данных создайте новый клиент.

## Работа с сообщениями канала

Запишите идентификатор тестового канала в `MM_CHANNEL_ID`. Добавьте одну из функций перед `main` в `bot.py`. Внутри блока `async with` после `print` вызовите `await send_message(client)` или `await read_history(client)`.

**Отправка сообщения.** Каждый запуск создаёт одно сообщение и выводит его идентификатор. Боту нужны права на публикацию в канале.

```python
async def send_message(client: MattermostClient) -> None:
    channel_id = os.environ["MM_CHANNEL_ID"]
    post = await client.posts.create(
        channel_id=channel_id,
        message="Hello from MatterAio!",
    )
    print(post.id)
```

**Чтение истории.** Итератор загружает страницы по мере необходимости и останавливается на неполной или пустой странице. Чтобы получить одну страницу, передайте идентификатор канала в `await client.posts.list(channel_id, page=0, per_page=100)`. Размер страницы — от 1 до 200 сообщений.

```python
async def read_history(client: MattermostClient) -> None:
    async for post in client.posts.iter_channel(os.environ["MM_CHANNEL_ID"], per_page=100):
        print(post.id)
```

## Получение WebSocket-событий

Запустите этот скрипт отдельно с теми же `MM_URL` и `MM_TOKEN`. Отправьте сообщение в доступный боту канал. Обработчик выведет идентификаторы канала и сообщения. Для остановки нажмите Ctrl+C.

```python
import asyncio
import os

from matteraio import MattermostEventDispatcher, MattermostWebSocketClient, PostedEvent

dispatcher = MattermostEventDispatcher()


@dispatcher.on(PostedEvent)
async def on_posted(event: PostedEvent) -> None:
    post = event.data.post
    print(post.channel_id, post.id)


async def main() -> None:
    async with MattermostWebSocketClient(
        base_url=os.environ["MM_URL"],
        token=os.environ["MM_TOKEN"],
    ) as websocket:
        await dispatcher.start(websocket)


asyncio.run(main())
```

Диспетчер проходит аутентификацию при запуске. В разделе [WebSocket](https://sergeydmitr.github.io/MatterAio/ru/endpoints/websocket/) описаны типизированные события, фильтры и повторное подключение.

## Обработка ошибок

| Исключение | Что проверить |
| --- | --- |
| `AuthError` | Проверьте токен (401) или права доступа к каналу (403). |
| `RateLimitError` | При HTTP 429 проверьте `retry_after`. Задержка указана в секундах, значение может быть `None`. |
| `TransportError` | Проверьте соединение. Даже при тайм-ауте сервер мог успеть сохранить сообщение. |
| `ResponseValidationError` | Проверьте формат ответа сервера. Не записывайте тело ответа в логи. |
| `WebSocketError` | Перед повторным подключением проверьте соединение и учётные данные. |

## Совместимость

MatterAio 1.2.0 поддерживает Mattermost начиная с 10.11. CI проверяет минимальную ветку, действующие версии с расширенной поддержкой (ESR) и актуальную стабильную ветку. Поддержка 10.11 со стороны Mattermost завершена. Для рабочих систем выберите поддерживаемую версию. Подробнее см. [матрицу серверов и различия API](https://sergeydmitr.github.io/MatterAio/ru/compatibility/).

CI запускает Python 3.11–3.15 на Ubuntu и Python 3.15 на Windows. Для каждой платформы выбирается последний доступный стабильный патч.

## Документация для ИИ-ассистентов

[llms.txt](https://sergeydmitr.github.io/MatterAio/llms.txt) · [llms-full.txt](https://sergeydmitr.github.io/MatterAio/llms-full.txt)

## Разработка

После изменения руководств или примеров обновите Markdown для Context7 и добавьте `ai/guides.md` в коммит.

```bash
python scripts/build_ai_docs.py --update
```

Соберите обе версии и откройте [локальный сайт](http://localhost:8000/ru/).

```bash
uv run --locked --only-group docs python scripts/build_docs.py
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Установите [uv](https://docs.astral.sh/uv/getting-started/installation/) и запустите проверки из корня репозитория.

```bash
uv sync --locked --all-groups
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked ruff check --select S src
uv run --locked mypy src tests
uv run --locked pytest -W error -m "not integration" --cov --cov-report=term --cov-report=xml --cov-report=html
uv run --locked python tests/check_coverage.py
```

Модульные тесты должны покрывать минимум 95% строк и 90% ветвлений. Откройте `htmlcov/index.html` локально или скачайте артефакт `coverage` из завершённого [запуска CI](https://github.com/Sergeydmitr/MatterAio/actions/workflows/ci.yml?query=branch%3Amain).

### Интеграционные тесты

Для каждой версии сервера запускайте отдельное окружение Docker Compose. Тесты создают учётные записи, команды, каналы, файлы и сообщения. Запускайте их только на временном локальном сервере. Последняя команда удаляет тестовые контейнеры и тома.

```bash
unset MATTERAIO_BASE_URL
export MATTERAIO_MM_VERSION=12.1.1
docker compose -f docker-compose.integration.yml up -d
MATTERAIO_RUN_INTEGRATION=1 uv run --locked pytest tests/integration -m integration
docker compose -f docker-compose.integration.yml down -v
```

## Как помочь проекту

В [сообщении об ошибке](https://github.com/Sergeydmitr/MatterAio/issues) укажите версии Python, MatterAio и Mattermost и приложите минимальный пример. Удалите токены и личные данные. Перед отправкой pull request добавьте тест на исправленную ошибку и запустите локальные проверки.

## Лицензия

[Apache License 2.0](https://github.com/Sergeydmitr/MatterAio/blob/main/LICENSE)
