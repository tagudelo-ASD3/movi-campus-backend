"""Unit tests for RecentService with the repository and the stop service mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.core.constants import MAX_RECENTS
from app.exceptions import NotFoundException
from app.models import Stop
from app.schemas.trip import TripRequest
from app.services.recent_service import RecentService


@pytest.fixture
def recents() -> MagicMock:
    """Mocked recent repository that returns what it records.

    @return: mock that stands for RecentRepository.
    @rtype: MagicMock
    """
    mock = MagicMock()
    mock.record.side_effect = lambda recent, keep: recent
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
def service(recents, stops) -> RecentService:
    """RecentService with the mocked collaborators.

    @param recents: mocked recent repository.
    @type recents: MagicMock
    @param stops: mocked stop service.
    @type stops: MagicMock
    @return: service under test.
    @rtype: RecentService
    """
    with patch("app.services.recent_service.RecentRepository", return_value=recents):
        with patch("app.services.recent_service.StopService", return_value=stops):
            return RecentService(MagicMock())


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


class TestRecentService:
    """Tests for RecentService."""

    def test_record_saves_the_search_keeping_the_limit(self, service, recents, stops, trip, faker):
        """Check that the search is saved for the user with the MAX_RECENTS limit.

        @param service: service under test.
        @type service: RecentService
        @param recents: mocked recent repository.
        @type recents: MagicMock
        @param stops: mocked stop service.
        @type stops: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)

        saved = service.record_recent(user_id, trip)

        assert (saved.user_id, saved.origin_stop_id, saved.destination_stop_id) == (
            user_id,
            trip.origin_id,
            trip.destination_id,
        )
        assert [call.args[0] for call in stops.get_stop.call_args_list] == [trip.origin_id, trip.destination_id]
        recents.record.assert_called_once_with(saved, MAX_RECENTS)

    def test_record_with_a_missing_stop_is_not_found(self, service, recents, stops, trip):
        """Check that the 404 of the stop service stops the save.

        @param service: service under test.
        @type service: RecentService
        @param recents: mocked recent repository.
        @type recents: MagicMock
        @param stops: mocked stop service.
        @type stops: MagicMock
        @param trip: request body.
        @type trip: TripRequest
        """
        stops.get_stop.side_effect = NotFoundException("La parada no existe")

        with pytest.raises(NotFoundException):
            service.record_recent(1, trip)

        recents.record.assert_not_called()

    def test_list_returns_at_most_the_limit(self, service, recents, faker):
        """Check that list asks the repository with MAX_RECENTS.

        @param service: service under test.
        @type service: RecentService
        @param recents: mocked recent repository.
        @type recents: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)

        assert service.list_recents(user_id) == recents.list_by_user.return_value
        recents.list_by_user.assert_called_once_with(user_id, MAX_RECENTS)
