"""Tests for the profile endpoints with the session and UserService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.constants import MAX_NAME_LENGTH
from app.core.messages import ValidationMessage
from app.exceptions import ConflictException
from app.main import create_app
from app.models.user import User
from app.routers.dependencies import get_auth_service, get_current_session, get_user_service
from app.services.auth_service import AuthenticatedSession
from app.services.user_service import UserService

PROFILE_URL = "/api/v1/users/me"


class TestProfileEndpoints:
    """Tests for GET and PUT /api/v1/users/me."""

    @pytest.fixture
    def user(self, faker) -> User:
        """Signed in user.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: user of the session.
        @rtype: User
        """
        return User(
            id=faker.random_int(min=1),
            name=faker.name(),
            email=faker.email(),
            password_hash=faker.sha256(),
            created_at=faker.date_time(),
        )

    @pytest.fixture
    def service(self, user) -> MagicMock:
        """Mocked UserService that applies the changes to the user.

        @param user: signed in user.
        @type user: User
        @return: mock that stands for UserService.
        @rtype: MagicMock
        """
        mock = MagicMock()

        def update_profile(current: User, data) -> User:
            current.name, current.email = data.name, data.email
            return current

        mock.update_profile.side_effect = update_profile
        return mock

    @pytest.fixture
    def api(self, user, service, faker) -> TestClient:
        """HTTP client of an app with a signed in user and the mocked service.

        @param user: signed in user.
        @type user: User
        @param service: mocked UserService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        session = AuthenticatedSession(user=user, token_id=faker.uuid4(), expires_at=faker.future_datetime())
        app.dependency_overrides[get_current_session] = lambda: session
        app.dependency_overrides[get_user_service] = lambda: service
        return TestClient(app)

    def test_get_returns_the_public_profile(self, api, user):
        """Check that GET answers the public data and never the password hash.

        @param api: HTTP test client.
        @type api: TestClient
        @param user: signed in user.
        @type user: User
        """
        response = api.get(PROFILE_URL)

        body = response.json()
        assert response.status_code == 200
        assert set(body) == {"id", "name", "email", "created_at"}
        assert (body["id"], body["name"], body["email"]) == (user.id, user.name, user.email)

    def test_put_updates_with_normalized_data(self, api, service, user, faker):
        """Check that PUT trims the name, normalizes the email and answers the updated profile.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked UserService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        name, email = faker.name(), faker.email()

        response = api.put(PROFILE_URL, json={"name": f"  {name} ", "email": f" {email.upper()} "})

        assert response.status_code == 200
        assert (response.json()["name"], response.json()["email"]) == (name, email.lower())
        current, data = service.update_profile.call_args.args
        assert current is user
        assert (data.name, data.email) == (name, email.lower())

    def test_put_returns_409_for_an_email_in_use(self, api, service, faker):
        """Check that the email of another account answers 409.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked UserService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.update_profile.side_effect = ConflictException(UserService.EMAIL_TAKEN_MESSAGE)

        response = api.put(PROFILE_URL, json={"name": faker.name(), "email": faker.email()})

        assert response.status_code == 409
        assert response.json()["error"]["message"] == UserService.EMAIL_TAKEN_MESSAGE

    @pytest.mark.parametrize(
        "field, value, expected, context",
        [
            ("name", "   ", ValidationMessage.NAME_REQUIRED, None),
            ("name", "x" * (MAX_NAME_LENGTH + 1), ValidationMessage.NAME_TOO_LONG, {"max_length": MAX_NAME_LENGTH}),
            ("email", "no-es-un-correo", ValidationMessage.EMAIL_INVALID, None),
        ],
    )
    def test_put_returns_422_for_invalid_fields(self, api, service, faker, field, value, expected, context):
        """Check that the registration rules also apply to the profile.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked UserService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @param field: field with the invalid value.
        @type field: str
        @param value: invalid value.
        @type value: str
        @param expected: expected validation message.
        @type expected: ValidationMessage
        @param context: values of the message placeholders.
        @type context: dict
        """
        body = {"name": faker.name(), "email": faker.email(), field: value}

        response = api.put(PROFILE_URL, json=body)

        assert response.status_code == 422
        assert response.json()["error"]["details"] == [
            {"field": field, "code": expected.code, "message": expected.format(context)}
        ]
        service.update_profile.assert_not_called()

    @pytest.mark.parametrize("missing", ["name", "email"])
    def test_put_requires_both_fields(self, api, service, faker, missing):
        """Check that PUT needs the name and the email.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked UserService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @param missing: field left out.
        @type missing: str
        """
        body = {"name": faker.name(), "email": faker.email()}
        del body[missing]

        response = api.put(PROFILE_URL, json=body)

        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["field"] == missing
        service.update_profile.assert_not_called()


class TestProfileWithoutSession:
    """Tests for the profile endpoints when the request has no token."""

    @pytest.mark.parametrize("method", ["get", "put"])
    def test_returns_401_without_token(self, method, faker):
        """Check that both endpoints are protected and the service is never built.

        @param method: HTTP method of the request.
        @type method: str
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        app = create_app()
        auth_service = MagicMock()
        user_service = MagicMock()
        app.dependency_overrides[get_auth_service] = lambda: auth_service
        app.dependency_overrides[get_user_service] = lambda: user_service

        body = {"name": faker.name(), "email": faker.email()}
        response = TestClient(app).request(method.upper(), PROFILE_URL, json=body)

        assert response.status_code == 401
        assert response.json()["error"]["message"] == "Debes iniciar sesión"
        auth_service.authenticate.assert_not_called()
        user_service.update_profile.assert_not_called()
