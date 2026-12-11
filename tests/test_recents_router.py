"""Tests for the recent trip endpoints with the session and RecentService mocked."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.messages import ValidationMessage
from app.exceptions import NotFoundException
from app.main import create_app
from app.models import Recent, Stop, User
from app.routers.dependencies import get_current_session, get_recent_service
from app.schemas.trip import TripRequest
from app.services.auth_service import AuthenticatedSession

RECENTS_URL = "/api/v1/recents"
SAVED_AT = datetime(2026, 12, 11, 8, 30)


def build_recent(faker) -> Recent:
    """Build a recent trip in memory with both stops.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: recent trip with id, stops and date.
    @rtype: Recent
    """
    origin, destination = (
        Stop(
            id=faker.unique.random_int(min=1),
            name=faker.street_name(),
            latitude=float(faker.latitude()),
            longitude=float(faker.longitude()),
        )
        for _ in range(2)
    )
    return Recent(
        id=faker.unique.random_int(min=1),
        origin_stop_id=origin.id,
        destination_stop_id=destination.id,
        origin=origin,
        destination=destination,
        saved_at=SAVED_AT,
    )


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
    """Mocked RecentService.

    @return: mock that stands for RecentService.
    @rtype: MagicMock
    """
    return MagicMock()


@pytest.fixture
def api(user, service, faker) -> TestClient:
    """HTTP client of an app with a signed in user and the mocked service.

    @param user: signed in user.
    @type user: User
    @param service: mocked RecentService.
    @type service: MagicMock
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: test client.
    @rtype: TestClient
    """
    app = create_app()
    session = AuthenticatedSession(user=user, token_id=faker.uuid4(), expires_at=faker.future_datetime())
    app.dependency_overrides[get_current_session] = lambda: session
    app.dependency_overrides[get_recent_service] = lambda: service
    return TestClient(app)


class TestRecentsEndpoints:
    """Tests for /api/v1/recents."""

    def test_get_lists_the_recent_trips(self, api, service, user, faker):
        """Check the 200 with the recent trips and their stops.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RecentService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        recent = build_recent(faker)
        service.list_recents.return_value = [recent]

        response = api.get(RECENTS_URL)
        body = response.json()[0]

        assert response.status_code == 200
        assert body["id"] == recent.id
        assert body["origin"]["name"] == recent.origin.name
        assert body["destination"]["id"] == recent.destination.id
        assert body["saved_at"] == SAVED_AT.isoformat()
        service.list_recents.assert_called_once_with(user.id)

    def test_post_records_the_search(self, api, service, user, faker):
        """Check the 201 and that the body reaches the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RecentService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        recent = build_recent(faker)
        service.record_recent.return_value = recent
        body = {"origin_id": recent.origin_stop_id, "destination_id": recent.destination_stop_id}

        response = api.post(RECENTS_URL, json=body)

        assert response.status_code == 201
        assert response.json()["id"] == recent.id
        service.record_recent.assert_called_once_with(user.id, TripRequest(**body))

    def test_post_with_the_same_stop_twice_is_a_validation_error(self, api, service):
        """Check the 422 with the SAME_STOP code when origin and destination are equal.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RecentService.
        @type service: MagicMock
        """
        response = api.post(RECENTS_URL, json={"origin_id": 5, "destination_id": 5})

        assert response.status_code == 422
        assert response.json()["error"]["details"][0]["code"] == ValidationMessage.SAME_STOP.code
        service.record_recent.assert_not_called()

    def test_post_with_a_missing_stop_is_not_found(self, api, service):
        """Check that the service not found becomes a 404.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RecentService.
        @type service: MagicMock
        """
        service.record_recent.side_effect = NotFoundException("La parada no existe")

        response = api.post(RECENTS_URL, json={"origin_id": 1, "destination_id": 2})

        assert response.status_code == 404

    @pytest.mark.parametrize("method", ["get", "post"])
    def test_needs_a_session(self, method):
        """Check that every endpoint answers 401 without a token.

        @param method: HTTP method.
        @type method: str
        """
        response = getattr(TestClient(create_app()), method)(RECENTS_URL)

        assert response.status_code == 401
