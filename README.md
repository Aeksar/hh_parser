# Job Scraper

Сервис поиска вакансий на hh.ru с Telegram-ботом и подписками на новые вакансии.
Пользователь задаёт должность, город, опыт и зарплату, а в ответ получает Excel-файл с подходящими вакансиями. Можно подписаться на запрос и получать только новые вакансии.

Учебный проект: цель — отработать микросервисную архитектуру, асинхронное взаимодействие через очередь сообщений и работу с несколькими хранилищами.

## Возможности

- **REST API** (FastAPI): создать задачу на парсинг и узнать её статус или результат.
- **Telegram-бот** (aiogram 3): диалог с вопросами о должности, городе, опыте и зарплате, результат приходит файлом `.xlsx`.
- **Подписки**: `/sub`, `/unsub`, `/my_sub`, рассылка новых вакансий по подписчикам.
- **Парсер** (Selenium + BeautifulSoup): обходит страницы выдачи hh.ru, сохраняет вакансии в MongoDB без дублей.
- **Планировщик** (Celery): периодически перезапускает запросы подписчиков и удаляет архивные вакансии.

## Архитектура

```mermaid
flowchart LR
    U[Пользователь] -->|Telegram| BOT[Bot<br/>aiogram]
    C[Клиент] -->|HTTP| API[API<br/>FastAPI]

    BOT -->|задача + reply_to| MQ[(RabbitMQ)]
    API -->|задача| MQ
    MQ --> PARSER[Parser<br/>Selenium + BS4]
    PARSER -->|результат по reply_to| MQ
    MQ -->|результат| BOT
    PARSER -->|новые вакансии| MQ

    SCH[Scheduler<br/>Celery beat] -->|задачи only_new| MQ

    BOT --- R[(Redis<br/>FSM, correlation_id)]
    API --- M[(MongoDB)]
    BOT --- M
    PARSER --- M
    SCH --- M
```

**Как проходит запрос**

1. Бот или API создаёт в MongoDB документ задачи со статусом `pending` и отправляет в RabbitMQ сообщение с `task_id`.
2. Бот дополнительно кладёт `correlation_id → chat_id` в Redis (с TTL), чтобы потом найти, кому отвечать.
3. Парсер забирает задачу, собирает URL поиска, обходит страницы выдачи, сохраняет вакансии (upsert) и отмечает задачу как `completed`.
4. Для запроса из бота парсер отвечает в очередь `reply_to` с тем же `correlation_id`, и бот отправляет пользователю файл.
5. Для запроса через API клиент опрашивает `GET /task/{task_id}`.
6. Для подписок планировщик по расписанию отправляет парсеру задачи с флагом `only_new`. Если находятся новые вакансии, они уходят подписчикам.

## Стек

| Область | Технологии |
|---|---|
| API | Python 3.12, FastAPI, Pydantic v2, pydantic-settings, Motor, aio-pika |
| Бот | aiogram 3, Redis (хранилище FSM), pandas + xlsxwriter |
| Парсер | Selenium (headless Chromium), BeautifulSoup4, pymongo, pika |
| Планировщик | Celery (beat), pika, pymongo |
| Инфраструктура | MongoDB 8, RabbitMQ 3, Redis 8, Docker, Docker Compose |
| Качество | pytest, pytest-asyncio, GitHub Actions |

## Структура репозитория

```
.
├── docker-compose.yaml        # инфраструктура и сервисы
├── mongo.env  rabbit.env  redis.env
├── Job_Scraper_API/           # FastAPI: POST /parse, GET /task/{id}
├── Job_Scraper_bot/           # Telegram-бот
├── Job_Scraper_parser/        # потребитель очереди, Selenium-парсер
└── Job_Scraper_scheduler/     # Celery: рассылка и очистка
```

## API

### `POST /parse`

Создаёт задачу на парсинг.

```json
{ "text": "Python developer", "city": "Воронеж", "salary": 100000 }
```

`text` обязателен (до 50 символов), `city` и `salary` необязательны. Ответ:

```json
{ "task_id": "686a5d72a176b3a863b0ed4f" }
```

### `GET /task/{task_id}`

| Статус задачи | Ответ |
|---|---|
| `pending` / `processing` | `{"status": "processing", "message": "..."}` |
| `completed` | `{"status": "completed", "result": [{company, job_name, city, link, salary}, ...]}` |
| не найдена | `404` |

Интерактивная документация доступна на `http://localhost:8000/docs`.

## Команды бота

| Команда | Описание |
|---|---|
| `/parse` | Пошаговый поиск: должность, город, опыт, зарплата (любой шаг можно пропустить) |
| `/sub <должность> <город>` | Подписаться на новые вакансии |
| `/unsub <должность> <город>` | Отписаться |
| `/my_sub` | Список подписок |

## Запуск

### 1. Инфраструктура

```bash
docker compose up -d mongo rabbit redis
```

Перед этим заполните `mongo.env`, `rabbit.env` и `redis.env` (логины и пароли).

### 2. Переменные окружения

В каждом сервисе есть свой `.env`. **Файлы `.env` не коммитятся**, храните их только локально.

| Сервис | Переменные |
|---|---|
| API | `MONGO_HOST`, `MONGO_PORT`, `MONGO_USER`, `MONGO_PASSWORD`, `MONGO_DB`, `MONGO_TEST_DB`, `RMQ_HOST`, `RMQ_PORT`, `RMQ_USER`, `RMQ_PASSWORD`, `RMQ_PRODUCE_QUEUE`, `RMQ_CONSUME_QUEUE` |
| Бот | `TOKEN` (токен от @BotFather), `MONGO_*`, `RMQ_HOST`, `RMG_PORT`, `RMQ_USER`, `RMQ_PWD`, `MQ_CONSUME_QUEUE`, `MQ_PRODUCE_RK`, `MQ_TTL`, `REDIS_HOST`, `REDIS_PORT`, `REDIS_USERNAME`, `REDIS_PASSWORD`, `REDIS_HOST_DB` |
| Парсер | `MONGO_*`, `RMQ_*` (как у бота), `MQ_CONSUME_QUEUE`, `MQ_PUBLISH_QUEUE`, `MQ_TTL` |
| Планировщик | `MONGO_*`, `RMQ_*` (как у бота), `MQ_PARSE_RK`, `MQ_BOT_RK`, `MQ_CONSUME_QUEUE`, `MQ_TTL` |

Имена очередей должны согласовываться между сервисами:

- `RMQ_PRODUCE_QUEUE` (API), `MQ_PRODUCE_RK` (бот) и `MQ_PARSE_RK` (планировщик) указывают на очередь, которую читает парсер (`MQ_CONSUME_QUEUE` парсера).
- `MQ_PUBLISH_QUEUE` парсера указывает на очередь, в которую приходят уведомления о новых вакансиях.

> Переменная порта RabbitMQ в боте, парсере и планировщике называется `RMG_PORT` (историческая опечатка), в API — `RMQ_PORT`.

### 3. Сервисы

Для каждого сервиса:

```bash
cd Job_Scraper_<service>
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

Парсеру нужны Chrome или Chromium. API запускается на `http://localhost:8000`.

## Тесты

```bash
cd Job_Scraper_API
pytest
```

Тестам нужен запущенный MongoDB и переменные окружения API. Тесты работают с отдельной базой `MONGO_TEST_DB` и очищают её перед каждым прогоном, RabbitMQ подменяется заглушкой. CI (GitHub Actions) поднимает MongoDB как service-контейнер.

## Статус и планы

Проект живой, часть узлов ещё допиливается.

- [x] API, бот, парсер, подписки, экспорт в Excel
- [x] Обмен через RabbitMQ по схеме запрос–ответ
- [x] Тесты API и CI
- [ ] Планировщик: запуск Celery worker и beat, согласование формата сообщений с ботом
- [ ] Docker Compose: сборка сервисов из исходников (`build:`), healthcheck, изоляция портов баз данных
- [ ] Один общий пакет для работы с MongoDB вместо копий в каждом сервисе
- [ ] Тесты парсера и бота, линтер
- [ ] Stable parser

## Дисклеймер

Проект создан в учебных целях. При использовании соблюдайте пользовательское соглашение hh.ru и не создавайте чрезмерную нагрузку на сайт.

## Автор

Aeksar · Telegram: [@Aaaaaalksndr](https://t.me/Aaaaaalksndr)