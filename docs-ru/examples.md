# Примеры кода

[Настройте окружение](quickstart.md#configure-the-bot). Сохраните каждый скрипт под указанным именем и запустите через Python в активированном окружении. Готовые файлы есть в [каталоге примеров](https://github.com/Sergeydmitr/MatterAio/tree/main/examples).

Для начала попробуйте [отправить сообщение](quickstart.md) или [создать бота с командами](bot.md).

## Проверить авторизацию {#errors}

Выведите имя бота или причину ошибки подключения.

```python title="error_handling.py"
--8<-- "error_handling.py"
```

## Прочитать историю канала {#pagination}

Получите до 25 сообщений из канала `MM_CHANNEL_ID` страницами по 10 записей.

```python title="async_pagination.py"
--8<-- "async_pagination.py"
```

## Прочитать обсуждение {#thread}

Укажите ID сообщения в `MM_POST_ID`. Скрипт выведет тексты сообщений.

```python title="read_thread.py"
--8<-- "read_thread.py"
```

## Добавить реакцию {#reaction}

Задайте ID тестового сообщения в `MM_POST_ID`. Бот добавит реакцию «палец вверх».

```python title="add_reaction.py"
--8<-- "add_reaction.py"
```

## Найти пользователей {#users}

Задайте поисковый запрос в `MM_QUERY`, например `alice`.

```python title="search_users.py"
--8<-- "search_users.py"
```

## Загрузить вложение {#upload}

Опубликуйте небольшой текстовый файл в канале `MM_CHANNEL_ID`. Сохраните ID файла для следующего примера.

```python title="upload_file.py"
--8<-- "upload_file.py"
```

## Скачать небольшой файл {#download}

Укажите ID файла в `MM_FILE_ID` и новый локальный путь в `MM_OUTPUT`. Скрипт загружает файл в память и не перезаписывает существующие файлы.

```python title="download_file.py"
--8<-- "download_file.py"
```

## Отслеживать сообщения {#listen}

Следите за ID новых сообщений канала `MM_CHANNEL_ID`. Для остановки нажмите Ctrl+C.

```python title="listen_events.py"
--8<-- "listen_events.py"
```

## Ответить на команду эха {#echo}

Отправьте `!echo hello` с другой учётной записи в канал `MM_CHANNEL_ID`. Бот пропускает текст с символом `@`. Для остановки нажмите Ctrl+C.

```python title="echo_bot.py"
--8<-- "echo_bot.py"
```
