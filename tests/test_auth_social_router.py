"""Tests for the Google and Apple login endpoints with AuthService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core import identity_providers
from app.core.constants import MAX_NAME_LENGTH
from app.core.messages import ValidationMessage
from app.exceptions import UnauthorizedException
from app.main import create_app
from app.routers.dependencies import get_auth_service
from app.schemas.auth import LoginResponse
from app.schemas.user import UserResponse


class TestSocialLoginEndpoints:
    """Tests for POST /api/v1/auth/google and POST /api/v1/auth/apple."""

    @pytest.fixture
    def service(self, faker) -> MagicMock:
        """Mocked AuthService whose login_with_provider returns a session.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: mock that stands for AuthService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.login_with_provider.return_value = LoginResponse(
            access_token=faker.sha256(),
            expires_in=3600,
            user=UserResponse(id=faker.random_int(min=1), name=faker.name(), email=faker.email(), created_at=faker.date_time()),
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

    @pytest.mark.parametrize(
        "path, provider",
        [("/api/v1/auth/google", identity_providers.google), ("/api/v1/auth/apple", identity_providers.apple)],
    )
    def test_returns_200_with_the_session(self, api, service, faker, path, provider):
        """Check that each endpoint uses its provider and answers the session.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @param path: endpoint under test.
        @type path: str
        @param provider: provider that the endpoint must use.
        @type provider: IdentityProvider
        """
        token, name = faker.sha256(), faker.name()

        response = api.post(path, json={"id_token": f"  {token} ", "name": f" {name} "})

        assert response.status_code == 200
        assert set(response.json()) == {"access_token", "token_type", "expires_in", "user"}
        used_provider, data = service.login_with_provider.call_args.args
        assert used_provider is provider
        assert (data.id_token, data.name) == (token, name)

    def test_name_is_optional(self, api, service, faker):
        """Check that the name can be left out and arrives as None.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        response = api.post("/api/v1/auth/google", json={"id_token": faker.sha256(), "name": "   "})

        assert response.status_code == 200
        assert service.login_with_provider.call_args.args[1].name is None

    def test_returns_401_when_the_provider_rejects_the_token(self, api, service, faker):
        """Check that a rejected token answers 401 with the provider message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        message = identity_providers.apple.error_message
        service.login_with_provider.side_effect = UnauthorizedException(message)

        response = api.post("/api/v1/auth/apple", json={"id_token": faker.sha256()})

        assert response.status_code == 401
        assert response.json() == {"error": {"code": "unauthorized", "message": message, "details": None}}

    @pytest.mark.parametrize(
        "body, field, expected",
        [
            ({"id_token": "   "}, "id_token", ValidationMessage.ID_TOKEN_REQUIRED),
            ({}, "id_token", ValidationMessage.REQUIRED),
        ],
    )
    def test_returns_422_without_token(self, api, service, body, field, expected):
        """Check that an empty or missing token answers 422 and the service is not called.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param body: JSON body sent.
        @type body: dict
        @param field: field that fails.
        @type field: str
        @param expected: expected validation message.
        @type expected: ValidationMessage
        """
        response = api.post("/api/v1/auth/google", json=body)

        assert response.status_code == 422
        assert {"field": field, "code": expected.code, "message": expected.text} in response.json()["error"]["details"]
        service.login_with_provider.assert_not_called()

    def test_returns_422_for_a_too_long_name(self, api, service, faker):
        """Check the edge case of a name longer than MAX_NAME_LENGTH.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked AuthService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        name = faker.pystr(min_chars=MAX_NAME_LENGTH + 1, max_chars=MAX_NAME_LENGTH + 1)

        response = api.post("/api/v1/auth/apple", json={"id_token": faker.sha256(), "name": name})

        expected = ValidationMessage.NAME_TOO_LONG
        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": "name", "code": expected.code, "message": expected.format({"max_length": MAX_NAME_LENGTH})}
        ]
        service.login_with_provider.assert_not_called()
