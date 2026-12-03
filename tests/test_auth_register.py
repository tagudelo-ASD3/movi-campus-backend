"""Tests for the account registration endpoint (SQLite in memory)."""

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import create_app
from app.models.user import User

REGISTER_URL = "/api/v1/auth/register"
VALID_USER = {"name": "Ana Pérez", "email": "ana@movicampus.co", "password": "secreta1"}


@pytest.fixture
def db_session() -> Session:
    """Provide a session over an empty in-memory database with all the tables.

    @return: generator that yields the session and drops the tables at the end.
    @rtype: Session
    """
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def api(db_session: Session) -> TestClient:
    """Provide an HTTP client whose requests use the in-memory database.

    @param db_session: session over the test database.
    @type db_session: Session
    @return: test client bound to a new app.
    @rtype: TestClient
    """
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def test_register_creates_user_without_password_in_response(api):
    """Check that a valid registration answers 201 with the public data only.

    @param api: HTTP test client.
    @type api: TestClient
    """
    response = api.post(REGISTER_URL, json=VALID_USER)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Ana Pérez"
    assert body["email"] == "ana@movicampus.co"
    assert set(body) == {"id", "name", "email", "created_at"}


def test_register_stores_a_bcrypt_hash(api, db_session):
    """Check that the password is stored as a bcrypt hash and not in plain text.

    @param api: HTTP test client.
    @type api: TestClient
    @param db_session: session over the test database.
    @type db_session: Session
    """
    api.post(REGISTER_URL, json=VALID_USER)

    user = db_session.query(User).one()
    assert user.password_hash != VALID_USER["password"]
    assert bcrypt.checkpw(b"secreta1", user.password_hash.encode("utf-8"))


def test_register_normalizes_email(api):
    """Check that the email is saved in lowercase and without spaces.

    @param api: HTTP test client.
    @type api: TestClient
    """
    response = api.post(REGISTER_URL, json={**VALID_USER, "email": "  Ana@MoviCampus.CO "})

    assert response.status_code == 201
    assert response.json()["email"] == "ana@movicampus.co"


def test_register_rejects_duplicated_email_with_409(api):
    """Check that the same email, even with other case, answers 409.

    @param api: HTTP test client.
    @type api: TestClient
    """
    api.post(REGISTER_URL, json=VALID_USER)
    response = api.post(REGISTER_URL, json={**VALID_USER, "email": "ANA@movicampus.co"})

    assert response.status_code == 409
    assert response.json()["error"]["message"] == "El correo ya está registrado"


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("email", "ana-movicampus.co", "El correo no es válido"),
        ("email", "ana@movicampus", "El correo no es válido"),
        ("email", "   ", "El correo no es válido"),
        ("password", "12345", "La contraseña debe tener al menos 6 caracteres"),
        ("password", "", "La contraseña debe tener al menos 6 caracteres"),
        ("name", "   ", "El nombre es obligatorio"),
    ],
)
def test_register_rejects_invalid_data_with_422(api, field, value, message):
    """Check that an invalid field answers 422 with its message in Spanish.

    @param api: HTTP test client.
    @type api: TestClient
    @param field: field sent with an invalid value.
    @type field: str
    @param value: invalid value.
    @type value: str
    @param message: expected error message for the field.
    @type message: str
    """
    response = api.post(REGISTER_URL, json={**VALID_USER, field: value})

    assert response.status_code == 422
    assert {"field": field, "message": message} in response.json()["error"]["details"]


def test_register_accepts_password_with_exactly_six_characters(api):
    """Check the limit: a password of 6 characters is accepted.

    @param api: HTTP test client.
    @type api: TestClient
    """
    response = api.post(REGISTER_URL, json={**VALID_USER, "password": "123456"})

    assert response.status_code == 201


def test_register_rejects_missing_fields_with_422(api):
    """Check that a body without the required fields answers 422.

    @param api: HTTP test client.
    @type api: TestClient
    """
    response = api.post(REGISTER_URL, json={})

    assert response.status_code == 422
    fields = {detail["field"] for detail in response.json()["error"]["details"]}
    assert fields == {"name", "email", "password"}
