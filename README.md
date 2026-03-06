# Agrobot Weather Alerts

Microservice for configuring climate alerts and receiving notifications when weather data exceeds user-defined thresholds. Built as part of the Agrobot agricultural management platform.

## Design Decisions

### External references instead of local user/field tables

We use a simple data model with only 3 tables: `alerts`, `weather_data`, and `notifications`. `user_id` and `location_id` are treated as external UUIDs — this service does not own user or field data. This keeps the microservice focused on the alerts domain while allowing other services to manage users and fields independently.

### `location_id` in `weather_data`

Weather data is indexed by `location_id`, which comes from the external ingestion job when it processes data from the weather provider. A geographic location may cover multiple fields.

### `location_id` in `alerts`

Alerts reference a `location_id` derived from a field's geographic location. Since multiple fields can share the same location, a single alert covers all fields at that location for a given event type — avoiding duplicate notifications.

### Single-query alert evaluation

The `evaluate_alerts` Celery task uses a single SQL query with a `LEFT JOIN` against existing notifications to find new matches. This is both efficient (one round-trip) and idempotent (the `UNIQUE(alert_id, weather_data_id)` constraint on notifications prevents duplicates).

### Notifications as trigger records
Notifications record the fact that an alert matched weather data, not the final user-facing message. A downstream service (out of scope) would enrich the notification with user/field data, compose a human-readable message, and deliver it via WhatsApp. This decouples alert evaluation from the delivery channel.

### No `field_id` in alerts
Although the challenge mentions users configure alerts "for their fields", the alert only needs `location_id` to match against weather data. The field-to-location mapping is the responsibility of the fields service. 
This avoids storing redundant data that doesn't participate in any logic.

### Evaluate all future forecasts
The background job evaluates all `weather_data` with `date >= today` rather than limiting to a specific horizon. Since the ingestion job already controls how many days ahead are available, adding a `days_ahead` field to alerts would be redundant. This could be a future enhancement if users need finer control.

### Celery fire-and-forget
The Celery task does not use a result backend. The outcome of each evaluation is persisted directly in the `notifications` table, making stored task results unnecessary and avoiding stale data accumulation in Redis.

## Tech Stack

| Component       | Technology                    |
|-----------------|-------------------------------|
| Framework       | FastAPI                       |
| ORM             | SQLAlchemy 2.x (async)        |
| Database        | PostgreSQL 16                 |
| Migrations      | Alembic                       |
| Background jobs | Celery + Redis                |
| Containers      | Docker + Docker Compose       |
| Testing         | pytest + pytest-asyncio + httpx |
| Linting         | ruff                          |

## Getting Started

### Prerequisites

- Docker and Docker Compose

### Start all services

```bash
docker-compose up --build
```

This starts 5 services: `api` (FastAPI on port 8000), `worker` (Celery), `beat` (Celery Beat scheduler), `db` (PostgreSQL 16), and `redis`.
The app will be available at `http://localhost:8000` and the interactive docs at `http://localhost:8000/docs`.

### Run migrations

```bash
docker-compose exec api alembic upgrade head
```

### Seed mock data

```bash
docker-compose exec api python -m app.seed
```

Generates weather data for 7 days across 3 locations, all event types, and 6 preconfigured alerts for 2 users.

### Run tests

```bash
docker-compose exec api pytest -v
```

### Lint

```bash
ruff check app/ tests/
```

## API

Base path: `/api/v1`

| Method   | Endpoint              | Description               |
|----------|-----------------------|---------------------------|
| `POST`   | `/alerts`             | Create a new alert        |
| `GET`    | `/alerts?user_id=`    | List alerts by user       |
| `GET`    | `/alerts/{alert_id}`  | Get alert by ID           |
| `PATCH`  | `/alerts/{alert_id}`  | Update threshold/active   |
| `DELETE` | `/alerts/{alert_id}`  | Delete an alert           |
| `GET`    | `/notifications?user_id=` | List notifications (paginated) |

Interactive docs available at `http://localhost:8000/docs` when the API is running.

## Configuration

Environment variables (see `.env.example`):

| Variable                      | Default                                            | Description                     |
|-------------------------------|----------------------------------------------------|---------------------------------|
| `DATABASE_URL`                | `postgresql+asyncpg://agrobot:agrobot@db:5432/agrobot` | PostgreSQL connection string |
| `REDIS_URL`                   | `redis://redis:6379/0`                             | Redis broker URL                |
| `ALERT_EVAL_INTERVAL_SECONDS` | `3600`                                             | Celery Beat evaluation interval |
| `LOG_LEVEL`                   | `INFO`                                             | Logging level                   |

## Production Considerations

This is a challenge/demo implementation. For production, the following would be needed:

- **Authentication & Authorization** — JWT or API key validation; ensure users can only access their own alerts/notifications. This could also be managed by an API gateway and HTTP headers.
- **Rate limiting** — Protect endpoints from abuse (e.g., via middleware or an API gateway).
- **Result backend for Celery** — If task results need tracking or retrying failed tasks.
- **Observability** — Metrics (Prometheus), tracing (OpenTelemetry), centralized log aggregation.
- **Database connection pooling** — PgBouncer or similar for high-concurrency scenarios.
- **CI/CD** — Automated testing, linting, and deployment pipeline.
- **Secrets management** — Vault or similar instead of `.env` files.
