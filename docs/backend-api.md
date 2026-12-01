# Backend и API Weekend Planner

> **Статус:** подробно описана изученная часть `catalog`. Это не полная спецификация API всего проекта.

## 1. Технологии и поток запроса

Backend построен на Django и Django REST Framework. Корневые маршруты находятся в `config/urls.py`, маршруты отдельных приложений подключаются через `include()`.

Для рассмотренных DRF endpoint общий поток выглядит так:

```text
HTTP request → urls.py → View → Serializer → Django ORM → DB
HTTP response ← View ← Serializer ← Django ORM ← DB
```

`View` обрабатывает запрос, `Serializer` проверяет и преобразует данные, ORM взаимодействует с моделями и базой данных.

## 2. Корневые маршруты

| Префикс | Подключаемый модуль |
|---|---|
| `/` | `frontend.urls` |
| `/admin/` | административная панель Django |
| `/api/` | `catalog.urls`, `albums.urls`, `planning.urls`, `notifications.urls` |
| `/api/auth/` | `accounts.urls` |
| `/api-auth/` | `rest_framework.urls` |

## 3. Endpoint приложения `accounts`

Маршруты авторизации подключены по префиксу `/api/auth/`.

| Endpoint | Метод | Назначение |
|---|---|---|
| `/api/auth/csrf/` | GET | Получение CSRF-токена |
| `/api/auth/register/` | POST | Регистрация пользователя и автоматический вход |
| `/api/auth/login/` | POST | Вход по email и паролю |
| `/api/auth/me/` | GET | Получение текущего пользователя |
| `/api/auth/logout/` | POST | Завершение текущей сессии |

Регистрация и вход используют JSON. Для POST-запросов Frontend получает CSRF-токен и передаёт его в заголовке `X-CSRFToken`. Сессионная cookie передаётся браузером в same-origin запросах. Подробный жизненный цикл авторизации описан в [`authentication.md`](authentication.md).

## 4. Изученные endpoint приложения `catalog`

| Endpoint | Метод | Представление | Назначение |
|---|---|---|---|
| `/api/objects/` | GET | `ObjectListCreateAPIView` | Получить список объектов |
| `/api/objects/` | POST | `ObjectListCreateAPIView` | Создать объект |
| `/api/objects/{pk}/` | GET | `ObjectDetailAPIView` | Получить объект |
| `/api/objects/{pk}/` | PUT | `ObjectDetailAPIView` | Полностью обновить объект |
| `/api/objects/{pk}/` | PATCH | `ObjectDetailAPIView` | Частично обновить объект |
| `/api/objects/{pk}/` | DELETE | `ObjectDetailAPIView` | Удалить объект |
| `/api/objects/{pk}/archive/` | POST | `ObjectArchiveAPIView` | Переместить объект в архив |
| `/api/objects/{pk}/restore/` | Не проверен | `ObjectRestoreAPIView` | Маршрут восстановления; метод и логика требуют проверки |
| `/api/calendar/` | Не проверен | `CalendarAPIView` | Маршрут календаря; методы и логика требуют проверки |

`{pk}` — целочисленный идентификатор объекта, передаваемый в представление.

## 5. Список и фильтрация объектов

`ObjectListCreateAPIView` использует `ListCreateAPIView` и требует авторизованного пользователя (`IsAuthenticated`). Для GET-запроса поддерживаются параметры:

| Параметр | Назначение |
|---|---|
| `archived` | Активные или архивные объекты (`true` / `false`) |
| `status` | Фильтр по статусу |
| `object_type` | Фильтр по типу объекта |
| `q` | Поиск по названию, описанию, адресу, стоимости, комментарию и названию категории |
| `category` | Один или несколько ID категорий |
| `date_from`, `date_to` | Фильтрация мероприятий по датам |
| `ordering` | Сортировка: `newest`, `oldest`, `title`, `-title` |

Выборка ограничивается объектами текущего пользователя. При создании владелец назначается сервером из `request.user`, а не берётся из данных клиента.

## 6. Просмотр и изменение объекта

`ObjectDetailAPIView` использует `RetrieveUpdateDestroyAPIView` и ограничивает queryset объектами текущего пользователя. Поэтому обращение к чужому объекту по `pk` не возвращает его содержимое через этот endpoint.

## 7. Архивация

`ObjectArchiveAPIView` обрабатывает POST-запрос. Перед обновлением `archived_at` проверяются владелец, отсутствие уже установленной даты архивации и статус `want_to_visit`. Архивация не удаляет саму запись.

## 8. Serializer для `SavedObject`

`SavedObjectSerializer` — `ModelSerializer`, который:

- преобразует данные модели в ответ API и проверяет входящие данные;
- принимает `images` как write-only необязательное поле;
- возвращает `photos` и `categories` как read-only данные;
- не позволяет клиенту менять `id`, `owner`, `archived_at`, `created_at`, `updated_at`;
- проверяет диапазон личной оценки и согласованность дат.

При создании Backend сохраняет `SavedObject`, затем создаёт отдельные `ObjectPhoto` для переданных изображений. При обновлении переданные изображения добавляются к существующим; показанный код не удаляет старые фотографии.

## 9. Доступ и ошибки

Для рассмотренных представлений используется `IsAuthenticated`. Дополнительно выборки ограничиваются `owner=request.user`, чтобы пользователь не мог просматривать или изменять чужие объекты.

Основные классы HTTP-ответов:

- `400` — ошибка валидации или некорректные данные;
- `401` / `403` — результат зависит от настроек DRF authentication и permission classes;
- `404` — объект не найден в queryset текущего пользователя;
- `405` — неподдерживаемый HTTP-метод.

Точные тела ответов и статус для неаутентифицированного запроса нужно подтвердить тестом или настройками DRF.

## 10. Что дополнить

- Просмотреть реализацию `ObjectRestoreAPIView` и `CalendarAPIView`.
- Составить endpoint-карту `accounts`, `albums`, `planning` и `notifications`.
- Зафиксировать точные схемы request/response, включая загрузку файлов.
- Проверить настройки аутентификации, CSRF, пагинации и обработки ошибок.
- При необходимости настроить OpenAPI/Swagger; наличие DRF само по себе не подтверждает, что такая спецификация уже генерируется.

