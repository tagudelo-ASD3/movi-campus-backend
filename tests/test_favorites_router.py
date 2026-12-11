"""Tests for the favorite endpoints with the session and FavoriteService mocked."""

from datetime import datetime
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.messages import ValidationMessage
from app.exceptions import ConflictException, NotFoundException
from app.main import create_app
from app.models import Favorite, Stop, User
from app.routers.dependencies import get_current_session, get_favorite_service
from app.schemas.trip import TripRequest
from app.services.auth_service import AuthenticatedSession

FAVORITES_URL = "/api/v1/favorites"
SAVED_AT = datetime(2026, 12, 11, 8, 30)


def build_favorite(faker) -> Favorite:
    """Build a favorite in memory with both stops.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: favorite with id, stops and date.
    @rtype: Favorite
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
    return Favorite(
        id=faker.unique.random_int(min=1),
        origin_stop_id=origin.id,
        destination_stop_id=destination.id,
        origin=origin,
        destination=destination,
        saved_at=SAVED_AT,
    )


def assert_favorite_body(body: dict, favorite: Favorite) -> None:
    """Check that a JSON body describes the favorite.

    @param body: JSON object of the response.
    @type body: dict
    @param favorite: expected favorite.
    @type favorite: Favorite
    """
    assert body == {
        "id": favorite.id,
        "origin": {
            "id": favorite.origin.id,
            "name": favorite.origin.name,
            "latitude": favorite.origin.latitude,
            "longitude": favorite.origin.longitude,
        },
        "destination": {
            "id": favorite.destination.id,
            "name": favorite.destination.name,
            "latitude": favorite.destination.latitude,
            "longitude": favorite.destination.longitude,
        },
        "saved_at": SAVED_AT.isoformat(),
    }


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
    """Mocked FavoriteService.

    @return: mock that stands for FavoriteService.
    @rtype: MagicMock
    """
    return MagicMock()


@pytest.fixture
def api(user, service, faker) -> TestClient:
    """HTTP client of an app with a signed in user and the mocked service.

    @param user: signed in user.
    @type user: User
    @param service: mocked FavoriteService.
    @type service: MagicMock
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: test client.
    @rtype: TestClient
    """
    app = create_app()
    session = AuthenticatedSession(user=user, token_id=faker.uuid4(), expires_at=faker.future_datetime())
    app.dependency_overrides[get_current_session] = lambda: session
    app.dependency_overrides[get_favorite_service] = lambda: service
    return TestClient(app)


class TestFavoritesEndpoints:
    """Tests for /api/v1/favorites."""

    def test_get_lists_the_favorites_of_the_user(self, api, service, user, faker):
        """Check the 200 with the favorites and their stops.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        favorite = build_favorite(faker)
        service.list_favorites.return_value = [favorite]

        response = api.get(FAVORITES_URL)

        assert response.status_code == 200
        assert len(response.json()) == 1
        assert_favorite_body(response.json()[0], favorite)
        service.list_favorites.assert_called_once_with(user.id)

    def test_post_saves_the_favorite(self, api, service, user, faker):
        """Check the 201 and that the body reaches the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        favorite = build_favorite(faker)
        service.add_favorite.return_value = favorite
        body = {"origin_id": favorite.origin_stop_id, "destination_id": favorite.destination_stop_id}

        response = api.post(FAVORITES_URL, json=body)

        assert response.status_code == 201
        assert_favorite_body(response.json(), favorite)
        service.add_favorite.assert_called_once_with(user.id, TripRequest(**body))

    def test_post_a_repeated_favorite_is_a_conflict(self, api, service):
        """Check that the service conflict becomes a 409 with its message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        """
        service.add_favorite.side_effect = ConflictException("Esta ruta ya está en tus favoritos")

        response = api.post(FAVORITES_URL, json={"origin_id": 1, "destination_id": 2})

        assert response.status_code == 409
        assert response.json()["error"]["message"] == "Esta ruta ya está en tus favoritos"

    def test_post_with_the_same_stop_twice_is_a_validation_error(self, api, service):
        """Check the 422 with the SAME_STOP code when origin and destination are equal.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        """
        response = api.post(FAVORITES_URL, json={"origin_id": 3, "destination_id": 3})

        assert response.status_code == 422
        detail = response.json()["error"]["details"][0]
        assert (detail["code"], detail["message"]) == (ValidationMessage.SAME_STOP.code, ValidationMessage.SAME_STOP.text)
        service.add_favorite.assert_not_called()

    @pytest.mark.parametrize(
        "body", [{}, {"origin_id": 0, "destination_id": 2}, {"origin_id": 1, "destination_id": "x"}]
    )
    def test_post_validates_the_stop_ids(self, api, service, body):
        """Check the 422 for a missing, zero or non numeric stop id.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        @param body: invalid body.
        @type body: dict
        """
        response = api.post(FAVORITES_URL, json=body)

        assert response.status_code == 422
        service.add_favorite.assert_not_called()

    def test_delete_removes_the_favorite(self, api, service, user, faker):
        """Check the 204 and that the id reaches the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        favorite_id = faker.random_int(min=1)

        response = api.delete(f"{FAVORITES_URL}/{favorite_id}")

        assert response.status_code == 204
        assert response.content == b""
        service.remove_favorite.assert_called_once_with(user.id, favorite_id)

    def test_delete_a_missing_favorite_is_not_found(self, api, service):
        """Check that the service not found becomes a 404.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked FavoriteService.
        @type service: MagicMock
        """
        service.remove_favorite.side_effect = NotFoundException("El favorito no existe")

        response = api.delete(f"{FAVORITES_URL}/7")

        assert response.status_code == 404
        assert response.json()["error"]["message"] == "El favorito no existe"

    @pytest.mark.parametrize("method, url", [("get", FAVORITES_URL), ("post", FAVORITES_URL), ("delete", f"{FAVORITES_URL}/1")])
    def test_needs_a_session(self, method, url):
        """Check that every endpoint answers 401 without a token.

        @param method: HTTP method.
        @type method: str
        @param url: endpoint path.
        @type url: str
        """
        response = getattr(TestClient(create_app()), method)(url)

        assert response.status_code == 401
