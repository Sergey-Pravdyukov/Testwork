# Secunda Directory API

REST API справочник **Организаций**, **Зданий**, **Деятельностей** на **FastAPI + SQLAlchemy + Alembic + PostgreSQL**.

## Базовые ограничения (реализованы)
- **БД**: PostgreSQL (см. `DATABASE_URL`).
- **Геопоиск**:
  - **Радиус**: SQL-выражение по формуле Хаверсина (lat/lon) в PostgreSQL.
  - **Прямоугольник (bbox)**: `latitude BETWEEN ... AND ...` и `longitude BETWEEN ... AND ...`.
- **API-key**: статический ключ в env, проверка через заголовок **`X-API-Key`**.
- **Дерево деятельностей**: максимум **3 уровня** (поле `activities.level` + CHECK constraint + проверка при создании).

## Definition of Done — статус (что реально работает)
- [x] **Есть миграции Alembic**, БД поднимается “с нуля”: `alembic upgrade head` (миграция `alembic/versions/0001_init.py`).
- [x] **Есть сидинг**, который заполняет БД тестовыми данными повторяемо на пустой БД: `python -m app.seed`.
  - В Docker сидинг включён по умолчанию: `SEED=1` (заполнит **пустую** БД один раз).
- [x] **Реализованы все требуемые методы**:
  - [x] организации в здании — `GET /buildings/{building_id}/organizations`
  - [x] организации по activity — `GET /activities/{activity_id}/organizations?include_children=true|false`
  - [x] geo-поиск (radius и bbox) — `GET /organizations/search/geo` (валидация “ровно один режим”)
  - [x] список зданий — `GET /buildings`
  - [x] организация по id — `GET /organizations/{organization_id}`
  - [x] поиск по activity с учетом потомков — `GET /organizations/search/activity` (`activity_id` или `activity_name`, `include_children`)
  - [x] поиск по названию — `GET /organizations/search?q=...`
- [x] **Ограничение глубины дерева activity до 3**:
  - на уровне БД: CHECK constraint `1 <= level <= 3`
  - на уровне API: при создании запрещается добавлять потомка к activity уровня 3
- [x] **API-key требуется на всех бизнес-эндпоинтах**, ответы JSON и единый формат ошибок.
  - Документация доступна без ключа: Swagger `/docs`, Redoc `/redoc`.
- [x] **Dockerfile + docker-compose**: `docker compose up --build` поднимает PostgreSQL и API, на старте прогоняются миграции (см. `docker/entrypoint.sh`).
- [x] **Минимальные smoke-тесты**: `tests/test_smoke.py` (401 без ключа + happy-path поиск/получение организации).

## Схема БД (ER)

```mermaid
erDiagram
  BUILDINGS ||--o{ ORGANIZATIONS : "building_id"
  ORGANIZATIONS ||--o{ ORGANIZATION_PHONES : "organization_id"
  ACTIVITIES ||--o{ ACTIVITIES : "parent_id"
  ORGANIZATIONS }o--o{ ACTIVITIES : "organization_activities"

  BUILDINGS {
    int id PK
    string address "unique, indexed"
    float latitude
    float longitude
  }

  ORGANIZATIONS {
    int id PK
    string name "indexed"
    int building_id FK
  }

  ORGANIZATION_PHONES {
    int id PK
    int organization_id FK "indexed"
    string phone
  }

  ACTIVITIES {
    int id PK
    string name "indexed"
    int parent_id FK "nullable"
    int level "1..3"
  }
```

### Ограничения и индексы
- **FK и каскады**:
  - `organizations.building_id -> buildings.id` (**RESTRICT**)
  - `organization_phones.organization_id -> organizations.id` (**CASCADE**)
  - `activities.parent_id -> activities.id` (**RESTRICT**, nullable)
  - `organization_activities.* -> organizations/activities` (**CASCADE**)
- **Ограничения**:
  - `activities.level` ограничен CHECK: \(1 \le level \le 3\)
  - уникальность вида деятельности на одном уровне: `UNIQUE(parent_id, name)`
  - (опционально, включено) уникальность телефона в рамках организации: `UNIQUE(organization_id, phone)`
- **Индексы**:
  - `buildings(address)` (unique)
  - `organizations(name)`, `organizations(building_id)`
  - `activities(name)`, `activities(parent_id)`
  - `organization_activities(activity_id)`

## Быстрый старт (Docker)
1) Задать ключ:

```bash
export API_KEY=dev-key
```

2) Поднять сервисы:

```bash
docker compose up --build
```

API будет на `http://localhost:8000`, Swagger на `http://localhost:8000/docs`.

### Сидинг (Docker)
- По умолчанию `docker-compose.yml` стартует API с `SEED=1` и заполняет **пустую** БД один раз (детерминированно).
- Управление объёмом данных:
  - `SEED_BUILDINGS` (5–20)
  - `SEED_ORGS` (20–100)

## Локальный старт (без Docker)
1) Поднять PostgreSQL и создать БД.
2) Создать `.env` на основе `env.example` (точное имя env-файла — `.env`).
3) Установить зависимости и прогнать миграции.

### Вариант A: Poetry (рекомендуется)

```bash
poetry install
poetry run alembic upgrade head
poetry run python -m app.seed
poetry run uvicorn app.main:app --reload
```

### Вариант B: venv + pip

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

### Сидинг (локально)
- Команда (повторяемо на пустой БД):

```bash
python -m app.seed
```

- Вариант через Poetry:

```bash
poetry run secunda-seed
```

## Инструкция по запуску (кратко)

### Локальный запуск
- **Установка зависимостей**: `poetry install` (или `pip install -e .` в venv)
- **Настройка env**: создать `.env` на основе `env.example` (минимум `DATABASE_URL`, `API_KEY`)
- **Миграции**: `poetry run alembic upgrade head`
- **Сидинг**: `poetry run python -m app.seed` (или `poetry run secunda-seed`)
- **Запуск API**: `poetry run uvicorn app.main:app --reload`

### Docker-запуск

```bash
docker compose up --build
```

## Миграции Alembic
- Прогнать миграции на чистой БД:

```bash
alembic upgrade head
```

- Создать новую миграцию (если меняли модели):

```bash
alembic revision --autogenerate -m "your message"
```

## Эндпоинты (основные)
- `GET /buildings`
- `GET /buildings/{building_id}/organizations`
- `GET /organizations/{organization_id}`
- `GET /organizations/search?q=...`
- `GET /activities/{activity_id}/organizations?include_children=true|false`
- `GET /organizations/search/activity?activity_id=...&include_children=true`
- `GET /organizations/search/geo?lat=..&lon=..&radius_m=..`
- `GET /organizations/search/geo?lat_min=..&lat_max=..&lon_min=..&lon_max=..`

## Примеры curl

```bash
curl -H "X-API-Key: dev-key" http://localhost:8000/buildings
```

### Список зданий: `GET /buildings`

#### 1) Успешно (200 OK) + пагинация

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "limit=5" \
  --data-urlencode "offset=0" \
  "http://localhost:8000/buildings"
```

#### 2) Не передали / неверный API key (401 Unauthorized)

```bash
curl -i "http://localhost:8000/buildings"
```

Пример ответа:

```json
{
  "error": {
    "code": "invalid_api_key",
    "message": "Invalid API key"
  }
}
```

#### 3) Невалидные параметры (422 Validation Error)
Например, `limit=0` (должен быть в диапазоне 1..500) или `offset=-1` (должен быть >= 0).

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "limit=0" \
  "http://localhost:8000/buildings"
```

### Организации в здании: `GET /buildings/{building_id}/organizations`

#### 1) Успешно (200 OK)
Возвращает **массив** организаций (может быть пустым `[]`). В каждом элементе есть `phones` и `activities`.

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/buildings/1/organizations"
```

Пример ответа:

```json
[
  {
    "id": 1,
    "name": "Организация 1",
    "building_id": 1,
    "phones": [{"id": 1, "phone": "+7-900-001-00"}],
    "activities": [{"id": 1, "name": "Еда", "parent_id": null, "level": 1}]
  }
]
```

#### 2) Не передали / неверный API key (401 Unauthorized)

```bash
curl -i "http://localhost:8000/buildings/1/organizations"
```

Пример ответа:

```json
{
  "error": {
    "code": "invalid_api_key",
    "message": "Invalid API key"
  }
}
```

#### 3) Здание не найдено (404 Not Found)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/buildings/999999/organizations"
```

Пример ответа:

```json
{
  "error": {
    "code": "building_not_found",
    "message": "Building not found"
  }
}
```

#### 4) Невалидный `building_id` (422 Validation Error)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/buildings/abc/organizations"
```

Пример ответа:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Validation failed",
    "details": [
      {
        "type": "int_parsing",
        "loc": ["path", "building_id"],
        "msg": "Input should be a valid integer, unable to parse string as an integer",
        "input": "abc"
      }
    ]
  }
}
```

### Организации по activity

Есть два способа:
- `GET /activities/{activity_id}/organizations?include_children=true|false`
- `GET /organizations/search/activity?activity_id=...&include_children=true|false` (или `activity_name=...`)

### Ограничение глубины дерева activity до 3: `POST /activities`
Глубина дерева ограничена **3 уровнями**. Попытка создать activity с `parent_id`, у которого `level=3`, вернёт **400** с кодом `activity_depth_limit_exceeded`.

> Примечание: при сидинге есть activity уровня 3, например `id=7` (Запчасти) или `id=8` (Аксессуары).

#### 1) Успешно создать activity на уровне 3 (201 Created)
Например, создать ребёнка для activity уровня 2 (`parent_id=6` — “Легковые”).

```bash
curl -i -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"name":"Шиномонтаж","parent_id":6}' \
  "http://localhost:8000/activities"
```

#### 2) Превышение глубины (400 Bad Request)
Создаём ребёнка для activity уровня 3 (`parent_id=7` или `8`).

```bash
curl -i -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"name":"Слишком глубоко","parent_id":7}' \
  "http://localhost:8000/activities"
```

Пример ответа:

```json
{
  "error": {
    "code": "activity_depth_limit_exceeded",
    "message": "Activity depth limit (3 levels) exceeded",
    "details": { "max_level": 3 }
  }
}
```

#### 3) Родитель не найден (404 Not Found)

```bash
curl -i -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"name":"Нет такого родителя","parent_id":999999}' \
  "http://localhost:8000/activities"
```

#### 4) Нет API key (401 Unauthorized)

```bash
curl -i -H "Content-Type: application/json" \
  -d '{"name":"Без ключа","parent_id":6}' \
  "http://localhost:8000/activities"
```

#### 5) Невалидные параметры (422 Validation Error)
Например, пустое имя (min_length=1).

```bash
curl -i -H "X-API-Key: dev-key" \
  -H "Content-Type: application/json" \
  -d '{"name":"","parent_id":6}' \
  "http://localhost:8000/activities"
```

### Организация по id: `GET /organizations/{organization_id}`

#### 1) Успешно (200 OK)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/1"
```

#### 2) Не передали / неверный API key (401 Unauthorized)

```bash
curl -i "http://localhost:8000/organizations/1"
```

#### 3) Организация не найдена (404 Not Found)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/999999"
```

#### 4) Невалидный `organization_id` (422 Validation Error)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/abc"
```

#### A) `GET /activities/{activity_id}/organizations`

##### 1) Успешно (200 OK)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/activities/5/organizations?include_children=false"
```

##### 2) Неверный API key (401 Unauthorized)

```bash
curl -i -H "X-API-Key: wrong" "http://localhost:8000/activities/5/organizations"
```

Пример ответа:

```json
{
  "error": {
    "code": "invalid_api_key",
    "message": "Invalid API key"
  }
}
```

##### 3) Activity не найдена (404 Not Found)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/activities/999999/organizations"
```

Пример ответа:

```json
{
  "error": {
    "code": "activity_not_found",
    "message": "Activity not found"
  }
}
```

##### 4) Невалидный `activity_id` (422 Validation Error)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/activities/abc/organizations"
```

#### B) `GET /organizations/search/activity`

##### 1) Успешно по `activity_id` (200 OK)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/search/activity?activity_id=5&include_children=true"
```

##### 1.1) Учет потомков: `include_children=false` vs `true` (200 OK)
Один и тот же `activity_id`, но с `include_children=true` результат должен быть **шире или равен**.

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "activity_id=1" \
  --data-urlencode "include_children=false" \
  "http://localhost:8000/organizations/search/activity"
```

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "activity_id=1" \
  --data-urlencode "include_children=true" \
  "http://localhost:8000/organizations/search/activity"
```

##### 2) Успешно по `activity_name` (200 OK)

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "activity_name=Грузовые" \
  --data-urlencode "include_children=true" \
  "http://localhost:8000/organizations/search/activity"
```

##### 3) Неверный режим (400 Bad Request): переданы оба параметра

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "activity_id=5" \
  --data-urlencode "activity_name=Грузовые" \
  "http://localhost:8000/organizations/search/activity"
```

Пример ответа:

```json
{
  "error": {
    "code": "activity_search_invalid_mode",
    "message": "Provide exactly one: activity_id OR activity_name"
  }
}
```

##### 4) Неверный режим (400 Bad Request): не передан ни один параметр

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/search/activity"
```

##### 5) Activity не найдена (404 Not Found)

```bash
curl -i -H "X-API-Key: dev-key" "http://localhost:8000/organizations/search/activity?activity_id=999999"
```

##### 6) Нет API key (401 Unauthorized)

```bash
curl -i -G \
  --data-urlencode "activity_id=1" \
  --data-urlencode "include_children=true" \
  "http://localhost:8000/organizations/search/activity"
```

##### 7) Невалидные параметры (422 Validation Error)
Например, `activity_id=0` (по схеме запроса должен быть >= 1).

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "activity_id=0" \
  "http://localhost:8000/organizations/search/activity"
```

```bash
curl -G -H "X-API-Key: dev-key" \
  --data-urlencode "q=Организация" \
  "http://localhost:8000/organizations/search"
```

### Поиск организаций по названию: `GET /organizations/search`

#### 1) Успешно (200 OK)

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "q=Организация" \
  --data-urlencode "limit=10" \
  --data-urlencode "offset=0" \
  "http://localhost:8000/organizations/search"
```

#### 2) Успешно, но ничего не найдено (200 OK, пустой список)

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "q=НесуществующаяОрганизация" \
  "http://localhost:8000/organizations/search"
```

#### 3) Нет API key (401 Unauthorized)

```bash
curl -i -G \
  --data-urlencode "q=Организация" \
  "http://localhost:8000/organizations/search"
```

#### 4) Невалидные параметры (422 Validation Error)
Например, `q` пустой/слишком короткий (min_length=1), либо `limit=0`.

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "q=" \
  "http://localhost:8000/organizations/search"
```

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "q=Организация" \
  --data-urlencode "limit=0" \
  "http://localhost:8000/organizations/search"
```

### Geo-поиск организаций: `GET /organizations/search/geo`

Есть 2 режима — нужно выбрать ровно один:
- **radius**: `lat`, `lon`, `radius_m`
- **bbox**: `lat_min`, `lat_max`, `lon_min`, `lon_max`

#### 1) Radius режим (200 OK)

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "lat=55.75" \
  --data-urlencode "lon=37.61" \
  --data-urlencode "radius_m=2000" \
  "http://localhost:8000/organizations/search/geo"
```

#### 2) BBox режим (200 OK)

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "lat_min=55.70" \
  --data-urlencode "lat_max=55.80" \
  --data-urlencode "lon_min=37.56" \
  --data-urlencode "lon_max=37.66" \
  "http://localhost:8000/organizations/search/geo"
```

#### 3) Неверный режим (400 Bad Request): передали оба режима сразу

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "lat=55.75" \
  --data-urlencode "lon=37.61" \
  --data-urlencode "radius_m=2000" \
  --data-urlencode "lat_min=55.70" \
  --data-urlencode "lat_max=55.80" \
  --data-urlencode "lon_min=37.56" \
  --data-urlencode "lon_max=37.66" \
  "http://localhost:8000/organizations/search/geo"
```

#### 4) Нет API key (401 Unauthorized)

```bash
curl -i -G \
  --data-urlencode "lat=55.75" \
  --data-urlencode "lon=37.61" \
  --data-urlencode "radius_m=2000" \
  "http://localhost:8000/organizations/search/geo"
```

#### 5) Невалидные параметры (422 Validation Error)
Например, отрицательный радиус.

```bash
curl -i -G -H "X-API-Key: dev-key" \
  --data-urlencode "lat=55.75" \
  --data-urlencode "lon=37.61" \
  --data-urlencode "radius_m=-1" \
  "http://localhost:8000/organizations/search/geo"
```

Альтернативная авторизация:

```bash
curl -H "Authorization: ApiKey dev-key" http://localhost:8000/buildings
```

## Quality checks (ruff)
- Линтер:

```bash
poetry run ruff check .
```

- Форматтер:

```bash
poetry run ruff format .
```

## Качество кода (опционально)
- Ruff (линтер/форматтер):

```bash
poetry run ruff check .
poetry run ruff format .
```

- Black (форматтер):

```bash
poetry run black .
```


