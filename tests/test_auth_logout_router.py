"""Tests for the logout endpoint and the dependency that protects the endpoints, with AuthService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.exceptions import UnauthorizedException
from app.main import create_app
from app.models.user import User
from app.routers.dependencies import get_auth_service
from app.services.auth_service import AuthenticatedSession, AuthService

LOGOUT_URL = "/api/v1/auth/logout"


class TestLogoutEndpoint:
    """Tests for POST /api/v1/auth/logout."""

    @pytest.fixture
    def session(self, faker) -> AuthenticatedSession:
        """Session that the mocked service finds for any token.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: authenticated session.
        @rtype: AuthenticatedSession
        """
        return AuthenticatedSession(
            user=User(id=faker.random_int(min=1)), token_id=faker.uuid4(), expires_at=faker.future_datetime()
        )

    @pytest.fixture
    def service(self, session) -> MagicMock:
        """Mocked AuthService that accepts any token.

        @param session: session returned by authenticate.
        @type session: AuthenticatedSession
        @return: mock that stands for AuthService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.authenticate.return_value = session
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

    def test_returns_204_and_closes_the_session(self, api, service, session, faker):
        """Check that a valid token answers 204 without body and its session is closed.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param session: session of the token.
        @type session: AuthenticatedSession
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        token = faker.sha256()

        response = api.post(LOGOUT_URL, headers={"Authorization": f"Bearer {token}"})

        assert response.status_code == 204
        assert response.content == b""
        service.authenticate.assert_called_once_with(token)
        service.logout.assert_called_once_with(session)

    @pytest.mark.parametrize("headers", [{}, {"Authorization": ""}, {"Authorization": "Basic dXNlcjpwYXNz"}, {"Authorization": "Bearer"}])
    def test_returns_401_without_a_bearer_token(self, api, service, headers):
        """Check that a missing header or another scheme answers 401 and asks to sign in.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param headers: headers sent.
        @type headers: dict
        """
        response = api.post(LOGOUT_URL, headers=headers)

        assert response.status_code == 401
        assert response.json() == {
            "error": {"code": "unauthorized", "message": AuthService.LOGIN_REQUIRED_MESSAGE, "details": None}
        }
        service.authenticate.assert_not_called()
        service.logout.assert_not_called()

    def test_returns_401_for_an_invalid_or_closed_token(self, api, service, faker):
        """Check that a token the service rejects answers 401 and nothing is closed.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.authenticate.side_effect = UnauthorizedException(AuthService.INVALID_SESSION_MESSAGE)

        response = api.post(LOGOUT_URL, headers={"Authorization": f"Bearer {faker.sha256()}"})

        assert response.status_code == 401
        assert response.json()["error"]["message"] == AuthService.INVALID_SESSION_MESSAGE
        service.logout.assert_not_called()

    def test_scheme_is_case_insensitive(self, api, service, faker):
        """Check that "bearer" in lowercase is also accepted.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        response = api.post(LOGOUT_URL, headers={"Authorization": f"bearer {faker.sha256()}"})

        assert response.status_code == 204

    def test_swagger_shows_the_bearer_security(self, api):
        """Check that the OpenAPI schema marks the logout as protected, so /docs shows the Authorize button.

        @param api: HTTP test client.
        @type api: TestClient
        """
        schema = api.get("/openapi.json").json()

        assert schema["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
        assert schema["paths"][LOGOUT_URL]["post"]["security"] == [{"HTTPBearer": []}]
