# Совместимость с серверами Mattermost

Обзор от 15 декабря 2026 года охватывает API MatterAio 1.1.3, с которого началась разработка 1.2.0.

## Целевые версии сервера

MatterAio 1.2.0 использует единый клиент API v4 для Mattermost **10.11 и новее**.
Интеграционные тесты охватывают последние исправления минимальной версии, каждую действующую
версию с расширенной поддержкой (ESR) и текущую стабильную серию. Промежуточные выпуски
проверены выборочно. Поддержка 10.11 со стороны Mattermost завершена. Для рабочих систем
выберите версию, которую разработчики продолжают поддерживать.

| Версия | Статус на дату обзора | Проверка | Интеграционные тесты |
| --- | --- | --- | --- |
| [12.1.1](https://github.com/mattermost/mattermost/releases/tag/v12.1.1) | Последняя стабильная | Сверка API и тесты на Team Edition | Обязательны |
| [11.7.16](https://github.com/mattermost/mattermost/releases/tag/v11.7.16) | ESR до 15 мая 2027 г. | Сверка API и тесты на Team Edition | Обязательны |
| [12.2.0](https://github.com/mattermost/mattermost/releases/tag/v12.2.0) | Предварительная | Только анализ будущей совместимости | Повторить после стабильного выпуска |
| [10.11.26](https://github.com/mattermost/mattermost/releases/tag/v10.11.26) | Минимальная серия, поддержка завершилась 15 августа 2026 г. | Сверка API и тесты на Team Edition | Обязательны |

Сроки ESR определяет [официальная политика выпусков](https://github.com/mattermost/docs/blob/bd09d959514c34e72a33c24663b5946682b656ec/source/product-overview/release-policy.md). В [таблице версий сервера](https://github.com/mattermost/docs/blob/bd09d959514c34e72a33c24663b5946682b656ec/source/product-overview/mattermost-server-releases.md)
на момент обзора указаны более ранние исправления. Перед фиксацией образов для CI и публикацией
проверьте номера исправлений и отметки о предварительных версиях в [списке выпусков](https://github.com/mattermost/mattermost/releases).

[Запуск на Preview](baseline-1.2.0.md#live-integration-run) охватывал работу с REST и доставку события `posted`.
Расширенные [интеграционные тесты](https://github.com/Sergeydmitr/MatterAio/blob/main/tests/integration/test_live_mattermost.py) используют PostgreSQL 16 и сверяют версию сервера,
если задана переменная `MATTERAIO_MM_VERSION`. Локально использовали серверные файлы и
настройки из образов Team Edition для Linux amd64 с соответствующими тегами. Контейнеры
запускали без веб-клиента и плагинов. Проверки охватывают отдельные сценарии работы с API,
поэтому не гарантируют совместимость всех маршрутов и конфигураций.

## Сравнение API

Сравнили исходные спецификации API v4 для [10.11.26](https://github.com/mattermost/mattermost/tree/v10.11.26/api/v4/source), [11.7.16](https://github.com/mattermost/mattermost/tree/v11.7.16/api/v4/source) и [12.1.1](https://github.com/mattermost/mattermost/tree/v12.1.1/api/v4/source).
Сверили HTTP-методы, нормализованные шаблоны маршрутов, параметры, тела запросов и схемы
ответов. При неоднозначностях изучили серверные обработчики. Поведение может зависеть от прав,
редакции и конфигурации сервера.

| Ресурс | Прямые методы | Вспомогательные методы | Результаты |
| --- | ---: | ---: | --- |
| Пользователи | 6 | 0 | Все три версии принимают `me` вместо ID. В новой схеме входа есть необязательный `voip_device_id`. |
| Команды | 14 | 2 | Параметр поиска переименован из `name` в `team_name`. Фактический URL прежний. |
| Каналы | 19 | 6 | Четыре псевдонима для участников и архивации и два итератора используют уже существующие операции. Все три обработчика удаления учитывают флаг окончательного удаления. |
| Сообщения | 12 | 1 | Новые спецификации допускают `silent` при создании и `propertyGroup` при получении сообщения, списка или обсуждения. Клиент их не передаёт. |
| Файлы | 3 | 0 | Маршруты загрузки, получения метаданных и скачивания совпадают. На сервере стоит проверить порядок полей multipart и пустые ID клиентов. |
| Реакции | 3 | 0 | Операции добавления, удаления и получения списка совпадают. |
| **Всего** | **57** | **9** | **66 публичных методов ресурсов** |

Все 57 прямых методов есть в трёх целевых версиях. Метод `users.me()` использует
[псевдоним текущего пользователя](https://github.com/mattermost/mattermost/blob/v12.1.1/api/v4/source/introduction.yaml#L56-L57). Остальные вспомогательные методы обходятся без новых
маршрутов. Для изученных полей достаточно общих моделей. Клиент допускает дополнительные поля,
проверяет обязательные и сообщает о неверном формате ответа.

В определениях WebSocket для [10.11](https://github.com/mattermost/mattermost/blob/v10.11.26/server/public/model/websocket_message.go), [действующей ESR](https://github.com/mattermost/mattermost/blob/v11.7.16/server/public/model/websocket_message.go) и [стабильной версии](https://github.com/mattermost/mattermost/blob/v12.1.1/server/public/model/websocket_message.go) есть
`authentication_challenge`, `hello`, `posted` и `status_change`. Для остальных событий
сохраняется универсальный формат. Версия сервера из `hello` полезна для диагностики.
REST-запросы работают независимо от WebSocket и без дополнительного запроса версии.

## Ограничения минимальной версии

[Модель частичного обновления канала в 10.11](https://github.com/mattermost/mattermost/blob/v10.11.26/server/public/model/channel.go) поддерживает `group_constrained`,
но в ней нет `autotranslation` и `managed_category_name`. В [11.7](https://github.com/mattermost/mattermost/blob/v11.7.16/server/public/model/channel.go) и [12.1](https://github.com/mattermost/mattermost/blob/v12.1.1/server/public/model/channel.go) доступны
оба поля. Не задавайте их в 10.11. MatterAio пропускает поля без значения. На всех трёх
серверах интеграционные тесты изменяют заголовок канала и проверяют его повторным чтением.

## Поведение сервера и проверки клиента

Обработчики сообщений в [10.11](https://github.com/mattermost/mattermost/blob/v10.11.26/server/channels/api4/post.go), [действующей ESR](https://github.com/mattermost/mattermost/blob/v11.7.16/server/channels/api4/post.go) и [стабильной версии](https://github.com/mattermost/mattermost/blob/v12.1.1/server/channels/api4/post.go)
применяют одинаковые правила для обсуждений.

- Если задан непустой `from_post`, укажите ненулевой `from_create_at`.
- Нельзя одновременно указывать ненулевые `from_create_at` и `from_update_at`.
- При `updates_only=True` обязателен ненулевой `from_update_at`, а направление `up` запрещено.
- Непустое направление должно быть `up` или `down`.
- При чтении канала `after` имеет приоритет над `before`. Тест сравнивает результат с запросом только по `after`.
- В [спецификации 10.11](https://github.com/mattermost/mattermost/blob/v10.11.26/api/v4/source/posts.yaml) у сообщений канала нет параметра `type`. В [11.7](https://github.com/mattermost/mattermost/blob/v11.7.16/api/v4/source/posts.yaml#L613-L617) и [12.1](https://github.com/mattermost/mattermost/blob/v12.1.1/api/v4/source/posts.yaml#L759-L763)
  он описан. На всех трёх серверах фильтр по `custom_matteraio` также возвращал обычные
  сообщения. SDK сохраняет порядок сервера и не фильтрует страницы локально.
- После удаления последней реакции все три версии вернули JSON `null`.
  Только для `reactions.list()` клиент заменяет такой ответ на `[]`.
- Результаты поиска могут включать сообщения с `matches: null`. Клиент сохраняет сообщения
  и возвращает пустой словарь для отсутствующих подсветок.
- Дополнительно проверены вход, отказ в анонимном доступе, пагинация участников, загрузка
  и скачивание файлов, обсуждения, аутентификация WebSocket и доставка события `posted`.

В MatterAio 1.2.0 сохранён публичный API. Параметры `silent`, `propertyGroup` и
`voip_device_id` в этот выпуск не входят.
