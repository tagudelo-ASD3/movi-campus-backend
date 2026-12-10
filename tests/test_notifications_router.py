"""Tests for the notification endpoints with the session and NotificationService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.messages import ValidationMessage
from app.main import create_app
from app.models.notification import Notification
from app.models.user import User
from app.routers.dependencies import get_auth_service, get_current_session, get_notification_service
from app.schemas.notification import NotificationPreferences
from app.services.auth_service import AuthenticatedSession
from app.services.notification_service import NotificationService

NOTIFICATIONS_URL = "/api/v1/notifications"
READ_ALL_URL = "/api/v1/notifications/read-all"
PREFERENCES_URL = "/api/v1/notifications/preferences"
PREFERENCE_FIELDS = ("bus", "service_changes", "favorites", "stops", "operational")


@pytest.fixture
def user(faker) -> User:
    """Signed in user.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: user of the session.
    @rtype: User
    """
    return User(id=faker.random_int(min=1), name=faker.name(), email=faker.email())


@pytest.fixture
def service() -> MagicMock:
    """Mocked NotificationService.

    @return: mock that stands for NotificationService.
    @rtype: MagicMock
    """
    mock = MagicMock()
    mock.get_preferences.return_value = NotificationService.DEFAULT_PREFERENCES
    mock.update_preferences.side_effect = lambda user_id, data: data
    return mock


@pytest.fixture
def api(user, service, faker) -> TestClient:
    """HTTP client of an app with a signed in user and the mocked service.

    @param user: signed in user.
    @type user: User
    @param service: mocked NotificationService.
    @type service: MagicMock
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: test client.
    @rtype: TestClient
    """
    app = create_app()
    session = AuthenticatedSession(user=user, token_id=faker.uuid4(), expires_at=faker.future_datetime())
    app.dependency_overrides[get_current_session] = lambda: session
    app.dependency_overrides[get_notification_service] = lambda: service
    return TestClient(app)


class TestPreferencesEndpoints:
    """Tests for GET and PUT /api/v1/notifications/preferences."""

    @pytest.fixture
    def body(self, faker) -> dict:
        """Valid body with random switches.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: JSON body.
        @rtype: dict
        """
        return {field: faker.pybool() for field in PREFERENCE_FIELDS}

    def test_get_returns_the_preferences_of_the_user(self, api, service, user):
        """Check that GET answers the five switches of the signed in user.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        """
        response = api.get(PREFERENCES_URL)

        assert response.status_code == 200
        assert response.json() == NotificationService.DEFAULT_PREFERENCES.model_dump()
        service.get_preferences.assert_called_once_with(user.id)

    def test_put_saves_and_returns_the_preferences(self, api, service, user, body):
        """Check that PUT sends the switches of the signed in user and answers them.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param body: valid body.
        @type body: dict
        """
        response = api.put(PREFERENCES_URL, json=body)

        assert response.status_code == 200
        assert response.json() == body
        service.update_preferences.assert_called_once_with(user.id, NotificationPreferences(**body))

    @pytest.mark.parametrize("field", PREFERENCE_FIELDS)
    def test_put_requires_every_switch(self, api, service, body, field):
        """Check that leaving out any switch answers 422 on that field.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param body: valid body.
        @type body: dict
        @param field: switch left out.
        @type field: str
        """
        del body[field]

        response = api.put(PREFERENCES_URL, json=body)

        expected = ValidationMessage.REQUIRED
        assert response.status_code == 422
        assert response.json()["error"]["details"] == [{"field": field, "code": expected.code, "message": expected.text}]
        service.update_preferences.assert_not_called()

    @pytest.mark.parametrize("value", ["true", 1, 0, None, "si"])
    def test_put_accepts_only_booleans(self, api, service, body, value):
        """Check that texts, numbers or null are rejected with the boolean message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param body: valid body.
        @type body: dict
        @param value: value that is not a JSON boolean.
        @type value: object
        """
        response = api.put(PREFERENCES_URL, json={**body, "bus": value})

        expected = ValidationMessage.NOT_BOOLEAN
        assert response.status_code == 422
        assert response.json()["error"]["details"] == [{"field": "bus", "code": expected.code, "message": expected.text}]
        service.update_preferences.assert_not_called()


class TestInboxEndpoints:
    """Tests for GET /api/v1/notifications and POST /api/v1/notifications/read-all."""

    def test_lists_the_notifications_of_the_user(self, api, service, user, faker):
        """Check that GET answers each notification with its public fields in the service order.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        rows = [
            Notification(
                id=faker.random_int(min=1),
                user_id=user.id,
                type=kind,
                title=faker.sentence(),
                message=faker.text(),
                read=read,
                created_at=faker.date_time(),
            )
            for kind, read in (("service", False), ("system", True))
        ]
        service.list_notifications.return_value = rows

        response = api.get(NOTIFICATIONS_URL)

        body = response.json()
        assert response.status_code == 200
        assert [set(item) for item in body] == [{"id", "type", "title", "message", "read", "created_at"}] * 2
        assert [(item["id"], item["type"], item["read"]) for item in body] == [(row.id, row.type, row.read) for row in rows]
        service.list_notifications.assert_called_once_with(user.id)

    def test_empty_inbox_returns_an_empty_list(self, api, service):
        """Check that a user without notifications gets [].

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        """
        service.list_notifications.return_value = []

        response = api.get(NOTIFICATIONS_URL)

        assert (response.status_code, response.json()) == (200, [])

    def test_read_all_returns_204(self, api, service, user):
        """Check that read-all answers 204 without body for the signed in user.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked NotificationService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        """
        response = api.post(READ_ALL_URL)

        assert (response.status_code, response.content) == (204, b"")
        service.mark_all_read.assert_called_once_with(user.id)


class TestNotificationsWithoutSession:
    """Tests for the notification endpoints when the request has no token."""

    @pytest.mark.parametrize(
        "method, url",
        [("get", PREFERENCES_URL), ("put", PREFERENCES_URL), ("get", NOTIFICATIONS_URL), ("post", READ_ALL_URL)],
    )
    def test_returns_401_without_token(self, method, url):
        """Check that every notification endpoint is protected and the service is never called.

        @param method: HTTP method of the request.
        @type method: str
        @param url: endpoint under test.
        @type url: str
        """
        app = create_app()
        auth_service, notification_service = MagicMock(), MagicMock()
        app.dependency_overrides[get_auth_service] = lambda: auth_service
        app.dependency_overrides[get_notification_service] = lambda: notification_service

        response = TestClient(app).request(method.upper(), url, json={})

        assert response.status_code == 401
        assert response.json()["error"]["message"] == "Debes iniciar sesión"
        assert notification_service.method_calls == []
