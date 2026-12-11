"""Unit tests for TripService with the trip repository mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.models import Bus, Route, RouteStop, Stop
from app.services.trip_service import TripService


def build_route(route_id: int, stop_ids, bus=None, coordinates=None) -> Route:
    """Build a route in memory that visits the given stops in order.

    @param route_id: identifier of the route.
    @type route_id: int
    @param stop_ids: identifiers of the stops, in the order the route visits them.
    @type stop_ids: Iterable[int]
    @param bus: bus assigned to the route, or None.
    @type bus: Optional[Bus]
    @param coordinates: (latitude, longitude) of each stop; all at the same point when None.
    @type coordinates: Optional[list[tuple[float, float]]]
    @return: route with its stop links.
    @rtype: Route
    """
    stop_ids = list(stop_ids)
    points = coordinates or [(4.6, -74.0)] * len(stop_ids)
    links = [
        RouteStop(
            position=position,
            stop=Stop(id=stop_id, name=f"Parada {stop_id}", latitude=latitude, longitude=longitude),
        )
        for position, (stop_id, (latitude, longitude)) in enumerate(zip(stop_ids, points), start=1)
    ]
    return Route(id=route_id, name=f"Ruta {route_id}", color="#1E4E8C", stop_links=links, bus=bus)


class TestTripService:
    """Tests for TripService.plan_trip."""

    @pytest.fixture
    def trips(self) -> MagicMock:
        """Mocked trip repository that finds no routes unless a test says otherwise.

        @return: mock that stands for TripRepository.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.find_routes_between.return_value = []
        return mock

    @pytest.fixture
    def service(self, trips) -> TripService:
        """TripService that uses the mocked repository.

        @param trips: mocked trip repository.
        @type trips: MagicMock
        @return: service under test.
        @rtype: TripService
        """
        with patch("app.services.trip_service.TripRepository", return_value=trips):
            return TripService(MagicMock())

    def test_asks_the_repository_for_the_origin_and_the_destination(self, service, trips):
        """Check that the two identifiers reach the repository in order.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        service.plan_trip(2, 4)

        trips.find_routes_between.assert_called_once_with(2, 4)

    def test_returns_an_empty_list_when_there_are_no_routes(self, service):
        """Check that having no route is not an error.

        @param service: service under test.
        @type service: TripService
        """
        assert service.plan_trip(1, 2) == []

    def test_steps_go_from_the_origin_to_the_destination_both_included(self, service, trips):
        """Check that the stops before the origin and after the destination are left out.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [build_route(1, [1, 2, 3, 4, 5])]

        option = service.plan_trip(2, 4)[0]

        assert [step.id for step in option.steps] == [2, 3, 4]
        assert option.stops_count == 3

    def test_a_trip_without_stops_in_between_counts_two_stops(self, service, trips):
        """Check that consecutive origin and destination give a trip of two stops.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [build_route(1, [1, 2, 3])]

        option = service.plan_trip(1, 2)[0]

        assert option.stops_count == 2
        assert [step.id for step in option.steps] == [1, 2]

    def test_includes_the_route_and_its_bus_with_the_arrival_estimate(self, service, trips):
        """Check that the route data and the bus eta are in the option.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        bus = Bus(id=7, code="Bus AN-101", status="En ruta", eta_minutes=5)
        trips.find_routes_between.return_value = [build_route(3, [1, 2], bus=bus)]

        option = service.plan_trip(1, 2)[0]

        assert (option.route_id, option.route_name, option.route_color) == (3, "Ruta 3", "#1E4E8C")
        assert (option.bus.code, option.bus.status, option.bus.eta_minutes) == (
            "Bus AN-101",
            "En ruta",
            5,
        )

    def test_bus_is_none_when_the_route_has_no_bus(self, service, trips):
        """Check that a route without a bus is still offered, with no bus.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [build_route(1, [1, 2])]

        assert service.plan_trip(1, 2)[0].bus is None

    def test_orders_the_options_with_the_fewest_stops_first(self, service, trips):
        """Check that the shorter trip comes first even if its route has a higher id.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [
            build_route(1, [1, 2, 3, 4]),
            build_route(2, [1, 4]),
        ]

        options = service.plan_trip(1, 4)

        assert [(option.route_id, option.stops_count) for option in options] == [(2, 2), (1, 4)]

    def test_options_with_the_same_stops_keep_the_order_of_their_id(self, service, trips):
        """Check that a tie in the number of stops keeps the order the repository gave.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [
            build_route(1, [1, 2, 3]),
            build_route(2, [1, 5, 3]),
            build_route(3, [1, 3]),
        ]

        options = service.plan_trip(1, 3)

        assert [option.route_id for option in options] == [3, 1, 2]

    def test_distance_adds_the_legs_between_the_trip_stops(self, service, trips):
        """Check that the distance only counts the stops from the origin to the destination.

        Each leg is 0.01 degrees of latitude, about 1.11 km.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        points = [(4.60, -74.0), (4.61, -74.0), (4.62, -74.0), (4.63, -74.0)]
        trips.find_routes_between.return_value = [build_route(1, [1, 2, 3, 4], coordinates=points)]

        option = service.plan_trip(2, 4)[0]

        assert option.distance_km == 2.2

    def test_duration_is_the_ride_at_average_speed_plus_the_stops_in_between(self, service, trips):
        """Check the estimate: 2.22 km at 20 km/h is 6.7 min, plus 1 min for the stop in between.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        points = [(4.60, -74.0), (4.61, -74.0), (4.62, -74.0)]
        trips.find_routes_between.return_value = [build_route(1, [1, 2, 3], coordinates=points)]

        option = service.plan_trip(1, 3)[0]

        assert option.duration_minutes == 8

    def test_a_trip_between_stops_at_the_same_point_takes_at_least_one_minute(self, service, trips):
        """Check the lower limit of the estimate.

        @param service: service under test.
        @type service: TripService
        @param trips: mocked trip repository.
        @type trips: MagicMock
        """
        trips.find_routes_between.return_value = [build_route(1, [1, 2])]

        option = service.plan_trip(1, 2)[0]

        assert option.distance_km == 0
        assert option.duration_minutes == 1
