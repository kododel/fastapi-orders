# Orders API

Небольшой, но рабочий backend для приёма заявок: с сайта, Telegram-бота или Avito.
Заявка создаётся, получает публичный номер, двигается по статусам, попадает
в список и в статистику. Всё закрыто ключом.

## Зачем этот проект

Он закрывает разрыв между «в профиле написано FastAPI, PostgreSQL, Docker» и
«на GitHub этого нет». Здесь есть код, тесты, Dockerfile и compose с Postgres,
а не скриншот из курса.

Что проверяет заказчик:

- REST API с валидацией и понятными ошибками;
- статусы заявки и запрет недопустимых переходов;
- фильтры, пагинация, статистика;
- авторизация по ключу;
- тесты, которые запускаются одной командой;
- запуск в Docker и переезд с SQLite на PostgreSQL без правки кода.

## Стек

- Python 3.12, FastAPI, Pydantic 2;
- SQLAlchemy 2, SQLite по умолчанию, PostgreSQL через `DATABASE_URL`;
- pytest и httpx для тестов;
- Docker и docker-compose для запуска с Postgres.

## Запуск локально

```bash
cd projects/fastapi-orders
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

Открыть `http://127.0.0.1:8000/docs`. Ключ по умолчанию `dev-key-change-me`,
лучше сразу задать свой:

```bash
API_KEY=my-secret .venv/bin/uvicorn app.main:app --reload
```

## Тесты

```bash
cd projects/fastapi-orders
.venv/bin/python -m pytest -q
```

13 тестов: здоровье, ключ, создание, валидация, список, фильтр, пагинация,
карточка, переходы статусов, запрет недопустимого перехода, статистика,
выгрузка в CSV и проверка ключа для неё.
Тесты поднимают отдельную SQLite-базу в памяти, внешняя база не нужна.

## Проверено 2026-11-23

- `pytest -q`: **13 passed**.
- `uvicorn` на порту 8017: `/health` вернул `{"status":"ok","version":"1.0.0"}`.
- OpenAPI: 7 путей, включая `/api/v1/orders` и `/api/v1/stats`.
- Создание заявки через curl: `201`, `public_id`, статус `new`, сумма `5000.00`.
- Dockerfile и compose с Postgres написаны, но **не запускались**: в среде
  сборки нет Docker. Это первый пункт для проверки на машине с Docker.

## Эндпоинты

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/health` | проверка живости, без ключа |
| POST | `/api/v1/orders` | создать заявку |
| GET | `/api/v1/orders` | список заявок, фильтр `status`, `limit`, `offset` |
| GET | `/api/v1/orders/export.csv` | выгрузка всех заявок в CSV |
| GET | `/api/v1/orders/{public_id}` | одна заявка |
| PATCH | `/api/v1/orders/{public_id}/status` | сменить статус |
| GET | `/api/v1/stats` | всего заявок, по статусам, сумма |

Ключ передаётся заголовком `X-API-Key`.

## Примеры

```bash
curl -s http://127.0.0.1:8000/health

curl -s -X POST http://127.0.0.1:8000/api/v1/orders \
  -H 'Content-Type: application/json' \
  -H 'X-API-Key: dev-key-change-me' \
  -d '{
    "client_name": "Анна",
    "contact": "@anna",
    "description": "Нужен Telegram-бот для записи клиентов",
    "amount": "5000.00",
    "source": "telegram"
  }'

curl -s 'http://127.0.0.1:8000/api/v1/orders?status=new&limit=10' \
  -H 'X-API-Key: dev-key-change-me'
```

## Статусы

```
new -> in_progress -> done
  \        /
   cancelled
```

`done` и `cancelled` конечные. Попытка перевести заказ обратно или прыгнуть
через шаг возвращает `409` с объяснением.

## Docker и PostgreSQL

```bash
cd projects/fastapi-orders
docker compose up --build
```

Поднимаются два контейнера: `api` и `db` (Postgres 16). Приложение ждёт
готовности базы и стартует на `http://127.0.0.1:8000`. Пароль в compose
демонстрационный, для продакшена его нужно заменить и вынести в `.env`.

Строка подключения для своего Postgres:

```
DATABASE_URL=postgresql+psycopg://user:password@host:5432/orders
```

## Решения, которые здесь есть

- **Публичный номер заявки** (`public_id`, UUID) вместо порядкового id:
  клиенту можно отдать ссылку, не показывая количество заказов.
- **Переходы статусов** описаны в одном месте (`crud.ALLOWED_TRANSITIONS`),
  а не размазаны по роутерам.
- **Валидация** на входе: длина полей, неотрицательная сумма, ограничение
  точности денег.
- **Ключ** сравнивается через `secrets.compare_digest`, чтобы не течь по времени.
- **SQLite для тестов и локального запуска**, Postgres для продакшена:
  код не меняется, меняется только `DATABASE_URL`.

## Чего здесь нет

- миграций Alembic: схема создаётся при старте, для больших проектов нужен Alembic;
- ролей и JWT: один ключ на сервис, для админки нужен отдельный слой;
- rate limiting и очередей: для потока заявок хватает, для публичного API нет;
- уведомлений: следующий шаг, webhook или Telegram-бот.

## Как использовать в заказах

- «Приём заявок с сайта»: этот API плюс форма на сайте.
- «Backend для Telegram-бота»: бот пишет заявки в API, менеджер смотрит статусы.
- «Интеграция с CRM»: API принимает заявку, а adapter отправляет её в CRM.
- «Админка заявок»: список, фильтры и статистика уже есть.
