"""Tests for the login endpoint with AuthService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.messages import ValidationMessage
from app.exceptions import UnauthorizedException
from app.main import create_app
from app.routers.dependencies import get_auth_service
from app.schemas.auth import LoginResponse
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService

LOGIN_URL = "/api/v1/auth/login"
INVALID_CREDENTIALS = AuthService.INVALID_CREDENTIALS_MESSAGE


class TestLoginEndpoint:
    """Tests for POST /api/v1/auth/login."""

    @pytest.fixture
    def service(self, faker) -> MagicMock:
        """Mocked AuthService whose login returns a session for the email it receives.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: mock that stands for AuthService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.login.side_effect = lambda data: LoginResponse(
            access_token=faker.sha256(),
            expires_in=3600,
            user=UserResponse(id=faker.random_int(min=1), name=faker.name(), email=data.email, created_at=faker.date_time()),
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
    def credentials(self, faker) -> dict:
        """Login body generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: JSON body with email and password.
        @rtype: dict
        """
        return {"email": faker.email(), "password": faker.password(length=10)}

    def test_returns_200_with_token_and_user(self, api, credentials):
        """Check that valid credentials answer 200 with the token and the public user data.

        @param api: HTTP test client.
        @type api: TestClient
        @param credentials: login body.
        @type credentials: dict
        """
        response = api.post(LOGIN_URL, json=credentials)

        body = response.json()
        assert response.status_code == 200
        assert set(body) == {"access_token", "token_type", "expires_in", "user"}
        assert body["token_type"] == "bearer"
        assert set(body["user"]) == {"id", "name", "email", "photo_url", "created_at"}

    def test_sends_normalized_email_to_the_service(self, api, service, credentials):
        """Check that the email reaches the service in lowercase and without spaces.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param credentials: login body.
        @type credentials: dict
        """
        api.post(LOGIN_URL, json={**credentials, "email": f"  {credentials['email'].upper()} "})

        assert service.login.call_args.args[0].email == credentials["email"].lower()

    def test_returns_401_with_generic_message(self, api, service, credentials):
        """Check that wrong credentials answer 401 with the generic message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param credentials: login body.
        @type credentials: dict
        """
        service.login.side_effect = UnauthorizedException(INVALID_CREDENTIALS)

        response = api.post(LOGIN_URL, json=credentials)

        assert response.status_code == 401
        assert response.json() == {"error": {"code": "unauthorized", "message": INVALID_CREDENTIALS, "details": None}}

    @pytest.mark.parametrize(
        "field, value, expected",
        [
            ("email", "   ", ValidationMessage.EMAIL_REQUIRED),
            ("password", "", ValidationMessage.PASSWORD_REQUIRED),
        ],
    )
    def test_returns_422_for_empty_fields(self, api, service, credentials, field, value, expected):
        """Check that an empty email or password answers 422 and the service is not called.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param credentials: login body.
        @type credentials: dict
        @param field: field sent empty.
        @type field: str
        @param value: empty value.
        @type value: str
        @param expected: expected validation message.
        @type expected: ValidationMessage
        """
        response = api.post(LOGIN_URL, json={**credentials, field: value})

        assert response.status_code == 422
        assert {"field": field, "code": expected.code, "message": expected.text} in response.json()["error"]["details"]
        service.login.assert_not_called()

    def test_password_rules_of_the_registration_do_not_apply(self, api, service, credentials, faker):
        """Check that a short password reaches the service, so it gets the generic 401 and no hint.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param credentials: login body.
        @type credentials: dict
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.login.side_effect = UnauthorizedException(INVALID_CREDENTIALS)

        response = api.post(LOGIN_URL, json={**credentials, "password": faker.pystr(min_chars=1, max_chars=5)})

        assert response.status_code == 401
        service.login.assert_called_once()
