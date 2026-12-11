"""Unit tests for FavoriteService with the repository and the stop service mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.core.constants import MAX_FAVORITES
from app.exceptions import BadRequestException, ConflictException, NotFoundException
from app.models import Favorite, Stop
from app.schemas.trip import TripRequest
from app.services.favorite_service import FavoriteService


@pytest.fixture
def favorites() -> MagicMock:
    """Mocked favorite repository with no favorites.

    @return: mock that stands for FavoriteRepository.
    @rtype: MagicMock
    """
    mock = MagicMock()
    mock.find.return_value = None
    mock.count_by_user.return_value = 0
    mock.create.side_effect = lambda favorite: favorite
    return mock


@pytest.fixture
def stops() -> MagicMock:
    """Mocked stop service where every stop exists.

    @return: mock that stands for StopService.
    @rtype: MagicMock
    """
    mock = MagicMock()
    mock.get_stop.side_effect = lambda stop_id: Stop(id=stop_id)
    return mock


@pytest.fixture
def service(favorites, stops) -> FavoriteService:
    """FavoriteService with the mocked collaborators.

    @param favorites: mocked favorite repository.
    @type favorites: MagicMock
    @param stops: mocked stop service.
    @type stops: MagicMock
    @return: service under test.
    @rtype: FavoriteService
    """
    with patch("app.services.favorite_service.FavoriteRepository", return_value=favorites):
        with patch("app.services.favorite_service.StopService", return_value=stops):
            return FavoriteService(MagicMock())


@pytest.fixture
def trip(faker) -> TripRequest:
    """Trip between two different random stops.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: request body.
    @rtype: TripRequest
    """
    origin = faker.random_int(min=1, max=50)
    return TripRequest(origin_id=origin, destination_id=origin + faker.random_int(min=1, max=50))


@pytest.fixture
def user_id(faker) -> int:
    """Identifier of the signed in user.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: a positive id.
    @rtype: int
    """
    return faker.random_int(min=1)


class TestFavoriteService:
    """Tests for FavoriteService."""

    def test_add_saves_the_trip_for_the_user(self, service, favorites, stops, trip, user_id):
        """Check that both stops are checked and the favorite has the user and the trip.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param stops: mocked stop service.
        @type stops: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        @param user_id: identifier of the user.
        @type user_id: int
        """
        favorite = service.add_favorite(user_id, trip)

        assert (favorite.user_id, favorite.origin_stop_id, favorite.destination_stop_id) == (
            user_id,
            trip.origin_id,
            trip.destination_id,
        )
        assert [call.args[0] for call in stops.get_stop.call_args_list] == [trip.origin_id, trip.destination_id]
        favorites.create.assert_called_once_with(favorite)

    def test_add_with_a_missing_stop_is_not_found(self, service, favorites, stops, trip, user_id):
        """Check that the 404 of the stop service stops the save.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param stops: mocked stop service.
        @type stops: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        @param user_id: identifier of the user.
        @type user_id: int
        """
        stops.get_stop.side_effect = NotFoundException("La parada no existe")

        with pytest.raises(NotFoundException):
            service.add_favorite(user_id, trip)

        favorites.create.assert_not_called()

    def test_add_rejects_a_trip_that_is_already_favorite(self, service, favorites, trip, user_id):
        """Check the 409 when the user saves the same trip twice.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        @param user_id: identifier of the user.
        @type user_id: int
        """
        favorites.find.return_value = Favorite(id=1)

        with pytest.raises(ConflictException) as error:
            service.add_favorite(user_id, trip)

        assert error.value.message == FavoriteService.FAVORITE_EXISTS_MESSAGE
        favorites.find.assert_called_once_with(user_id, trip.origin_id, trip.destination_id)
        favorites.create.assert_not_called()

    def test_add_rejects_more_than_the_limit(self, service, favorites, trip, user_id):
        """Check the 400 when the user already has the most favorites allowed.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        @param user_id: identifier of the user.
        @type user_id: int
        """
        favorites.count_by_user.return_value = MAX_FAVORITES

        with pytest.raises(BadRequestException) as error:
            service.add_favorite(user_id, trip)

        assert error.value.message == FavoriteService.TOO_MANY_FAVORITES_MESSAGE
        favorites.create.assert_not_called()

    def test_remove_deletes_the_favorite_of_the_user(self, service, favorites, user_id, faker):
        """Check that remove looks the favorite up by owner and deletes it.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param user_id: identifier of the user.
        @type user_id: int
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        favorite_id = faker.random_int(min=1)
        favorite = Favorite(id=favorite_id)
        favorites.get_for_user.return_value = favorite

        service.remove_favorite(user_id, favorite_id)

        favorites.get_for_user.assert_called_once_with(favorite_id, user_id)
        favorites.delete.assert_called_once_with(favorite)

    def test_remove_a_missing_favorite_is_not_found(self, service, favorites, user_id):
        """Check the 404 when the favorite does not exist or belongs to someone else.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param user_id: identifier of the user.
        @type user_id: int
        """
        favorites.get_for_user.return_value = None

        with pytest.raises(NotFoundException) as error:
            service.remove_favorite(user_id, 99)

        assert error.value.message == FavoriteService.FAVORITE_NOT_FOUND_MESSAGE
        favorites.delete.assert_not_called()

    def test_list_returns_the_favorites_of_the_user(self, service, favorites, user_id):
        """Check that list asks the repository for the user favorites.

        @param service: service under test.
        @type service: FavoriteService
        @param favorites: mocked favorite repository.
        @type favorites: MagicMock
        @param user_id: identifier of the user.
        @type user_id: int
        """
        favorites.list_by_user.return_value = [Favorite(id=1)]

        assert service.list_favorites(user_id) == favorites.list_by_user.return_value
        favorites.list_by_user.assert_called_once_with(user_id)
