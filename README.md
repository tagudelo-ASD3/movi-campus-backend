# MoviCampus - Backend

API REST de **MoviCampus** construida con **Python + FastAPI + MySQL**. Atiende al frontend (React + Vite) en `movi-campus-front`.

## Requisitos

- Python 3.9 o superior
- MySQL 8

## Puesta en marcha

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # completar la base de datos, JWT_SECRET_KEY, GOOGLE_CLIENT_ID y APPLE_CLIENT_ID (DB_SSL_CA solo si la base exige TLS)
alembic upgrade head          # aplicar migraciones
uvicorn app.main:app --reload # http://localhost:8000/docs
```

## Comandos

```bash
pytest                 # pruebas
ruff check app tests   # lint
alembic revision --autogenerate -m "mensaje"   # nueva migración
python -m app.seeds.transit   # cargar rutas, paradas y buses iniciales
python -m app.seeds.notifications correo@ejemplo.com   # enviar las notificaciones de ejemplo a un usuario
```

## Despliegue de prueba

El archivo `render.yaml` publica la API en Render (plan gratuito) contra una base MySQL 8 en la nube, por ejemplo Aiven.

1. En Render: New > Blueprint, elegir este repositorio y completar `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `GOOGLE_CLIENT_ID` y `APPLE_CLIENT_ID`.
2. Subir el certificado CA de la base como Secret File con el nombre `ca.pem` (queda en `/etc/secrets/ca.pem`, que es el valor de `DB_SSL_CA`).
3. Cada arranque aplica las migraciones y carga las rutas, paradas y buses con `python -m app.seeds.transit`.

En el plan gratuito el servicio se duerme tras 15 minutos sin uso (la primera petición tarda cerca de un minuto) y las fotos de perfil subidas se borran en cada despliegue.

## Arquitectura

El proyecto se organiza **por capas**. Cada dominio tiene un archivo en cada capa y la petición recorre siempre el mismo camino:

```
router  →  service  →  repository  →  model (MySQL)
   ↑          ↑
schemas   exceptions
```

- **routers** reciben la petición HTTP, validan con los schemas y llaman al servicio. No tienen lógica de negocio.
- **services** contienen las reglas de negocio y lanzan excepciones propias (`NotFoundException`, `ConflictException`...).
- **repositories** son el único lugar que habla con la base de datos.
- **models** son las tablas (SQLAlchemy) y **schemas** los contratos de entrada y salida (Pydantic).

## Estructura

```
movi-campus-backend/
├── app/
│   ├── main.py              # create_app: CORS, manejadores de errores y routers
│   ├── core/
│   │   ├── config.py        # variables de entorno (pydantic-settings)
│   │   └── database.py      # engine, sesión y Base de SQLAlchemy
│   ├── exceptions/
│   │   ├── base.py          # AppException y sus subclases por código HTTP
│   │   └── handlers.py      # respuesta de error estándar
│   ├── routers/             # endpoints por dominio, agrupados en api_router (hoy solo /health)
│   ├── schemas/             # modelos Pydantic de request y response
│   ├── models/              # tablas SQLAlchemy
│   ├── seeds/               # datos iniciales (data/transit.json) y su cargador
│   ├── services/            # lógica de negocio
│   ├── repositories/        # acceso a datos, uno por entidad
│   └── utils/               # funciones puras reutilizables
├── alembic/                 # migraciones de base de datos
├── tests/                   # pruebas con pytest
├── .env.example
├── requirements.txt
└── requirements-dev.txt
```

Las carpetas sin código tienen un `.gitkeep`. Cada archivo se crea en la subtarea de Jira que lo necesita, no antes.

`JWT_SECRET_KEY` firma los tokens de sesión. Debe tener al menos 32 caracteres y no se comparte ni se sube al repositorio. Para generar una:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

`GOOGLE_CLIENT_ID` y `APPLE_CLIENT_ID` son los identificadores de MoviCampus en Google y en Apple (el Services ID). El backend solo acepta los tokens de inicio de sesión emitidos para esos identificadores. Son obligatorios: sin ellos la aplicación no arranca.

Las fotos de perfil se guardan en la carpeta `UPLOAD_DIR` (`uploads` por defecto, ignorada por git) y se sirven en `/uploads/photos/<archivo>`. Se aceptan JPG, PNG y WEBP de máximo 2 MB.

## Dominios

Archivos que se irán creando en cada capa según la HU:

| Dominio | Prefijo | HU en Jira |
|---|---|---|
| Autenticación | `/api/v1/auth` | SCRUM-31 |
| Usuarios y perfil | `/api/v1/users` | SCRUM-31 |
| Notificaciones | `/api/v1/notifications` | SCRUM-31 |
| Rutas | `/api/v1/routes` | SCRUM-32 |
| Paradas | `/api/v1/stops` | SCRUM-32 |
| Buses | `/api/v1/buses` | SCRUM-32 |
| Planificador de viajes | `/api/v1/trips` | SCRUM-32 |
| Favoritos | `/api/v1/favorites` | SCRUM-32 |
| Recientes | `/api/v1/recents` | SCRUM-32 |

## Formato de errores

Todas las respuestas de error tienen la misma forma:

```json
{
  "error": {
    "code": "conflict",
    "message": "El correo ya está registrado",
    "details": null
  }
}
```

En los errores de validación (422), `details` lista cada campo inválido con un código numérico y el mensaje en español. Los mensajes y sus códigos están en la clase `ValidationMessage` de `app/core/messages.py`:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Los datos enviados no son válidos",
    "details": [
      { "field": "email", "code": 2002, "message": "El correo no es válido" }
    ]
  }
}
```

| Códigos | Tipo de error |
|---|---|
| 1000 a 1099 | Generales del cuerpo de la petición (obligatorio, JSON inválido...) |
| 1100 a 1199 | Tipo de dato equivocado |
| 1200 a 1299 | Fechas |
| 1300 a 1399 | Largo y límites numéricos |
| 1400 a 1499 | Valores permitidos |
| 2000 a 2099 | Reglas de la cuenta de usuario |
| 3000 a 3099 | Reglas de los viajes (origen y destino iguales) |

## Convenciones

- Código (carpetas, archivos, clases y funciones) en inglés. Mensajes para el usuario en español.
- Un archivo por dominio en cada capa: `routers/favorites.py`, `services/favorite_service.py`, `repositories/favorite_repository.py`.
- Documentación en inglés con docstrings estilo `@param`:
  - Cada archivo `.py` empieza con un docstring de una línea que explica qué contiene.
  - Cada función, método y clase lleva docstring con `@param` y `@type` por parámetro, `@return` y `@rtype` si devuelve algo, y `@raise` si lanza excepciones.

  ```python
  """User service: business rules for user accounts."""


  def get_user(user_id: int) -> User:
      """Find a user by id.

      @param user_id: user identifier.
      @type user_id: int
      @return: the user found.
      @rtype: User
      @raise NotFoundException: if the user does not exist.
      """
  ```
- Los routers no acceden a la base de datos. Los servicios no devuelven respuestas HTTP.
- Commits con Conventional Commits (`feat:`, `fix:`, `docs:`...) y la clave del ticket de Jira.
