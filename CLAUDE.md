# CLAUDE.md — Agrobot Weather Alerts

## Proyecto

Sistema de Alertas Climáticas para Agrobot. Un microservicio que permite a los usuarios configurar alertas climáticas y recibir notificaciones cuando los datos meteorológicos superan los umbrales definidos.

Este archivo es la fuente de verdad del diseño.

## Stack

- **Framework:** FastAPI
- **ORM:** SQLAlchemy 2.x con asyncpg (async)
- **Base de datos:** PostgreSQL 16
- **Migraciones:** Alembic (con soporte async)
- **Background jobs:** Celery + Redis como broker
- **Contenedores:** Docker + Docker Compose
- **Testing:** pytest + pytest-asyncio + httpx (AsyncClient)
- **Linting:** ruff

## Reglas de código

### General
- Python 3.12+
- Tipado estricto en todas las funciones (parámetros y retornos).
- Usar `UUID` como tipo de ID en todos los modelos.
- No usar `Any` salvo que sea estrictamente necesario.
- Imports absolutos siempre (ej: `from app.models.alert import Alert`, nunca imports relativos).
- Docstrings en servicios y tasks, no en endpoints (los schemas ya documentan la API).
- Siempre corré ruff check antes de dar por terminado un archivo
- Después de cada etapa, levanta los containers y verifica que compila/corre antes de seguir.
- Logs y documentación deben ser en inglés.
- Corre los tests después de cada etapa, verifica que compila/corre antes de seguir.

### FastAPI
- Usar APIRouter, nunca definir rutas en `main.py` directamente.
- Versionado: todos los routers bajo el prefix `/api/v1`.
- Dependency injection para la sesión de DB via `Depends(get_db)`.
- Responses tipadas con `response_model` en cada endpoint.
- Status codes explícitos: 201 para creación, 204 para delete, etc.

### SQLAlchemy
- Usar el estilo declarativo 2.x con `DeclarativeBase` y `Mapped[]`.
- Nunca usar el estilo legacy (Column, String, etc.).
- Sesiones async con `async_session` factory.
- Nunca hacer queries en los endpoints — toda la lógica de DB va en los servicios (`app/services/`).

### Pydantic
- Schemas separados para request y response (ej: `AlertCreate`, `AlertUpdate`, `AlertResponse`).
- Usar `model_config = ConfigDict(from_attributes=True)` en schemas de response.
- Validaciones de negocio en los schemas (ej: threshold entre 0.0 y 1.0).

### Errores
- Todas las excepciones custom heredan de `AppException` (definida en `app/exceptions/`).
- El exception handler global en `main.py` captura `AppException` y devuelve formato unificado:
  ```json
  {
    "error_code": "NOT_FOUND",
    "detail": "Alert with id {id} not found",
    "timestamp": "ISO8601"
  }
  ```
- Nunca usar `raise HTTPException` directamente en servicios. Solo usar las excepciones custom.
- En endpoints, no usar try/except — dejar que las excepciones custom propaguen al handler global.

### Logging
- Usar `logging` estándar de Python con formato estructurado.
- Logger por módulo: `logger = logging.getLogger(__name__)`
- Loguear en servicios y tasks, no en endpoints.
- Niveles: INFO para operaciones exitosas, WARNING para situaciones recuperables, ERROR para fallos con traceback.

### Celery
- Configuración en `app/tasks/celery_app.py`.
- Broker: Redis. No se necesita result backend (fire-and-forget).
- La task `evaluate_alerts` debe ser idempotente: si se ejecuta dos veces seguidas, no debe crear notificaciones duplicadas.
- Beat schedule configurable via variable de entorno `ALERT_EVAL_INTERVAL_SECONDS`.

### Tests
- Fixtures de DB en `tests/conftest.py` con transaction rollback por test.
- Usar `httpx.AsyncClient` con la app de FastAPI para tests de API.
- Nombrar tests descriptivamente: `test_evaluate_alerts_creates_notification_when_threshold_exceeded`.

### Docker
- `docker-compose.yml` con 5 servicios: api, worker, beat, db (postgres), redis.
- Variables de entorno en `.env` (con `.env.example` commiteado).

## Comandos útiles

```bash
# Levantar todo
docker compose up --build

# Correr migraciones
docker compose exec api alembic upgrade head

# Correr seed
docker compose exec api python -m app.seed

# Correr tests
docker compose exec api pytest -v

# Lint
ruff check app/ tests/
```