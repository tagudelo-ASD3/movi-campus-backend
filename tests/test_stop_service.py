"""Unit tests for StopService with the stop repository mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import NotFoundException
from app.models import Route, RouteStop, Stop
from app.services.stop_service import StopService

ORIGIN = (4.600, -74.000)


def build_stop(stop_id: int, name: str, latitude: float, longitude: float, routes=()) -> Stop:
    """Build a stop in memory that belongs to the given routes.

    @param stop_id: identifier of the stop.
    @type stop_id: int
    @param name: name of the stop.
    @type name: str
    @param latitude: latitude of the stop.
    @type latitude: float
    @param longitude: longitude of the stop.
    @type longitude: float
    @param routes: routes that pass through the stop.
    @type routes: Iterable[Route]
    @return: stop with its links to the routes.
    @rtype: Stop
    """
    return Stop(
        id=stop_id,
        name=name,
        latitude=latitude,
        longitude=longitude,
        route_links=[RouteStop(position=1, route=route) for route in routes],
    )


class TestStopService:
    """Tests for StopService.search_stops and get_stop."""

    @pytest.fixture
    def stops(self) -> MagicMock:
        """Mocked stop repository.

        @return: mock that stands for StopRepository.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def service(self, stops) -> StopService:
        """StopService that uses the mocked repository.

        @param stops: mocked stop repository.
        @type stops: MagicMock
        @return: service under test.
        @rtype: StopService
        """
        with patch("app.services.stop_service.StopRepository", return_value=stops):
            return StopService(MagicMock())

    @pytest.fixture
    def far_to_near(self, faker) -> list:
        """Three stops on the same meridian, listed from the farthest to the nearest to ORIGIN.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: the stops, in the order a name search would return them.
        @rtype: list
        """
        return [
            build_stop(1, faker.street_name(), 4.700, -74.000),
            build_stop(2, faker.street_name(), 4.620, -74.000),
            build_stop(3, faker.street_name(), 4.601, -74.000),
        ]

    def test_without_coordinates_keeps_the_order_and_has_no_distance(
        self, service, stops, far_to_near
    ):
        """Check that without a point the repository order is kept and no distance is given.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param far_to_near: stops returned by the repository.
        @type far_to_near: list
        """
        stops.search_by_name.return_value = far_to_near

        found = service.search_stops(None, None, None)

        assert [stop.id for stop in found] == [1, 2, 3]
        assert all(stop.distance_meters is None for stop in found)

    def test_text_is_normalized_before_searching(self, service, stops):
        """Check that the repository receives the text in lowercase, without accents or spaces.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        """
        stops.search_by_name.return_value = []

        service.search_stops("  CAFETERÍA ", None, None)

        stops.search_by_name.assert_called_once_with("cafeteria")

    @pytest.mark.parametrize("search", [None, "", "   "])
    def test_missing_or_blank_text_searches_every_stop(self, service, stops, search):
        """Check that no text, or only spaces, asks the repository for every stop.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param search: missing or blank text.
        @type search: Optional[str]
        """
        stops.search_by_name.return_value = []

        service.search_stops(search, None, None)

        stops.search_by_name.assert_called_once_with("")

    def test_orders_by_distance_when_coordinates_are_given(self, service, stops, far_to_near):
        """Check that the stops come from the nearest to the farthest, each with its distance.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param far_to_near: stops returned by the repository.
        @type far_to_near: list
        """
        stops.search_by_name.return_value = far_to_near

        found = service.search_stops(None, *ORIGIN)

        distances = [stop.distance_meters for stop in found]
        assert [stop.id for stop in found] == [3, 2, 1]
        assert distances == sorted(distances)
        assert distances[0] == pytest.approx(111, abs=1)
        assert all(isinstance(distance, int) for distance in distances)

    def test_distance_is_zero_at_the_same_point(self, service, stops, faker):
        """Check that a stop at the exact point sent is at 0 meters.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        stops.search_by_name.return_value = [build_stop(1, faker.street_name(), *ORIGIN)]

        found = service.search_stops(None, *ORIGIN)

        assert found[0].distance_meters == 0

    def test_text_and_coordinates_work_together(self, service, stops, far_to_near):
        """Check that the text filters the stops and the coordinates only order them.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param far_to_near: stops returned by the repository.
        @type far_to_near: list
        """
        stops.search_by_name.return_value = far_to_near[:2]

        found = service.search_stops("Parada", *ORIGIN)

        stops.search_by_name.assert_called_once_with("parada")
        assert [stop.id for stop in found] == [2, 1]

    def test_each_stop_has_its_routes(self, service, stops, faker):
        """Check that the routes that pass through a stop are included, with their color.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        routes = [
            Route(id=1, name=faker.word(), color="#1E4E8C"),
            Route(id=2, name=faker.word(), color="#27ae60"),
        ]
        stops.search_by_name.return_value = [build_stop(1, faker.street_name(), *ORIGIN, routes)]

        found = service.search_stops(None, None, None)

        assert [(route.id, route.color) for route in found[0].routes] == [
            (1, "#1E4E8C"),
            (2, "#27ae60"),
        ]

    def test_circular_route_is_listed_only_once(self, service, stops, faker):
        """Check that a circular route passing twice through a stop is not duplicated.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        circular_route = Route(id=1, name=faker.word(), color="#1E4E8C")
        other_route = Route(id=2, name=faker.word(), color="#27ae60")
        stop = Stop(
            id=1,
            name=faker.street_name(),
            latitude=ORIGIN[0],
            longitude=ORIGIN[1],
            route_links=[
                RouteStop(position=1, route=circular_route),
                RouteStop(position=2, route=other_route),
                RouteStop(position=3, route=circular_route),
            ],
        )
        stops.search_by_name.return_value = [stop]

        found = service.search_stops(None, None, None)

        assert [route.id for route in found[0].routes] == [1, 2]

    def test_returns_an_empty_list_when_nothing_matches(self, service, stops):
        """Check that having no stops is not an error.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        """
        stops.search_by_name.return_value = []

        assert service.search_stops("nada", *ORIGIN) == []

    def test_get_stop_returns_the_stop(self, service, stops, faker):
        """Check that get_stop returns what the repository finds.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        stop_id = faker.random_int(min=1)

        assert service.get_stop(stop_id) == stops.get.return_value
        stops.get.assert_called_once_with(stop_id)

    def test_get_stop_that_does_not_exist_is_not_found(self, service, stops):
        """Check the 404 when the repository finds no stop.

        @param service: service under test.
        @type service: StopService
        @param stops: mocked stop repository.
        @type stops: MagicMock
        """
        stops.get.return_value = None

        with pytest.raises(NotFoundException) as error:
            service.get_stop(9999)

        assert error.value.message == StopService.STOP_NOT_FOUND_MESSAGE

