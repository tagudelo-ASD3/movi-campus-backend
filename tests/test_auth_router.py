"""Tests for the registration endpoint with AuthService mocked."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.constants import MIN_PASSWORD_LENGTH
from app.core.messages import ValidationMessage
from app.exceptions import ConflictException
from app.main import create_app
from app.models.user import User
from app.routers.auth import get_auth_service

REGISTER_URL = "/api/v1/auth/register"


class TestRegisterEndpoint:
    """Tests for POST /api/v1/auth/register."""

    @pytest.fixture
    def service(self) -> MagicMock:
        """Mocked AuthService that returns the user it receives.

        @return: mock that stands for AuthService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.register_user.side_effect = lambda data: User(
            id=1, name=data.name, email=data.email, created_at=datetime.now()
        )
        return mock

    @pytest.fixture
    def api(self, service) -> TestClient:
        """HTTP client of an app whose AuthService is the mock.

        @param service: mocked AuthService.
        @type service: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        app.dependency_overrides[get_auth_service] = lambda: service
        return TestClient(app)

    @pytest.fixture
    def payload(self, faker) -> dict:
        """Valid registration body generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: JSON body with name, email and password.
        @rtype: dict
        """
        return {"name": faker.name(), "email": faker.email(), "password": faker.password(length=10)}

    def test_returns_201_without_password(self, api, payload):
        """Check that a valid registration answers 201 with the public data only.

        @param api: HTTP test client.
        @type api: TestClient
        @param payload: valid registration body.
        @type payload: dict
        """
        response = api.post(REGISTER_URL, json=payload)

        assert response.status_code == 201
        assert set(response.json()) == {"id", "name", "email", "created_at"}
        assert response.json()["email"] == payload["email"]

    def test_sends_normalized_email_to_the_service(self, api, service, payload):
        """Check that the email reaches the service in lowercase and without spaces.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param payload: valid registration body.
        @type payload: dict
        """
        api.post(REGISTER_URL, json={**payload, "email": f"  {payload['email'].upper()} "})

        sent = service.register_user.call_args.args[0]
        assert sent.email == payload["email"].lower()

    def test_returns_409_when_the_email_exists(self, api, service, payload):
        """Check that a ConflictException from the service answers 409.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param payload: valid registration body.
        @type payload: dict
        """
        service.register_user.side_effect = ConflictException("El correo ya está registrado")

        response = api.post(REGISTER_URL, json=payload)

        assert response.status_code == 409
        assert response.json()["error"]["message"] == "El correo ya está registrado"

    @pytest.mark.parametrize(
        "field, value, expected",
        [
            ("email", "sin-arroba.co", ValidationMessage.EMAIL_INVALID),
            ("email", "nombre@dominio", ValidationMessage.EMAIL_INVALID),
            ("email", "   ", ValidationMessage.EMAIL_INVALID),
            ("password", "x" * (MIN_PASSWORD_LENGTH - 1), ValidationMessage.PASSWORD_TOO_SHORT),
            ("password", "", ValidationMessage.PASSWORD_TOO_SHORT),
            ("name", "   ", ValidationMessage.NAME_REQUIRED),
        ],
    )
    def test_returns_422_for_invalid_data(self, api, service, payload, field, value, expected):
        """Check that an invalid field answers 422 in Spanish and the service is not called.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param payload: valid registration body.
        @type payload: dict
        @param field: field sent with an invalid value.
        @type field: str
        @param value: invalid value.
        @type value: str
        @param expected: expected validation message for the field.
        @type expected: ValidationMessage
        """
        response = api.post(REGISTER_URL, json={**payload, field: value})

        assert response.status_code == 422
        detail = {"field": field, "code": expected.code, "message": expected.format({"min_length": MIN_PASSWORD_LENGTH})}
        assert detail in response.json()["error"]["details"]
        service.register_user.assert_not_called()

    def test_accepts_password_with_the_minimum_length(self, api, payload, faker):
        """Check the limit: a password with exactly the minimum length is accepted.

        @param api: HTTP test client.
        @type api: TestClient
        @param payload: valid registration body.
        @type payload: dict
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        password = faker.password(length=MIN_PASSWORD_LENGTH)

        response = api.post(REGISTER_URL, json={**payload, "password": password})

        assert response.status_code == 201

    def test_returns_422_when_fields_are_missing(self, api):
        """Check that an empty body answers 422 listing the three required fields.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.post(REGISTER_URL, json={})

        assert response.status_code == 422
        fields = {detail["field"] for detail in response.json()["error"]["details"]}
        assert fields == {"name", "email", "password"}
