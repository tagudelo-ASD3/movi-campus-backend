"""Tests for TripRepository against a real database (SQLite in memory)."""

import pytest
from sqlalchemy import event

from app.models import Stop
from app.repositories.trip_repository import TripRepository
from app.seeds.transit import seed_transit
from app.services.trip_service import TripService

STOPS = ["Parada A", "Parada B", "Parada C", "Parada D", "Parada E", "P1", "P2", "P3", "P4", "P5"]

DATA = {
    "stops": [
        {"name": name, "latitude": 4.6 + index / 100, "longitude": -74.0}
        for index, name in enumerate(STOPS)
    ],
    "routes": [
        {
            "name": "Ruta 1",
            "color": "#111111",
            "schedule": {},
            "stops": ["Parada A", "Parada B", "Parada C", "Parada D"],
            "bus": {"code": "B-1", "status": "En ruta", "eta_minutes": 2},
        },
        {
            "name": "Ruta 2",
            "color": "#222222",
            "schedule": {},
            "stops": ["Parada D", "Parada B", "Parada E"],
            "bus": {"code": "B-2", "status": "En ruta", "eta_minutes": 4},
        },
        {
            "name": "Ruta 3",
            "color": "#333333",
            "schedule": {},
            "stops": ["Parada A", "Parada C"],
            "bus": {"code": "B-3", "status": "En parada", "eta_minutes": 6},
        },
        {
            "name": "Ruta Circular",
            "color": "#444444",
            "schedule": {},
            "stops": ["P1", "P2", "P3", "P4", "P1", "P5"],
            "bus": {"code": "B-4", "status": "En ruta", "eta_minutes": 5},
        },
    ],
}


class TestTripRepository:
    """Tests for TripRepository.find_routes_between."""

    @pytest.fixture
    def stop_ids(self, session) -> dict:
        """Save the stops and the routes, then clear the session so every read hits the database.

        @param session: in-memory database session.
        @type session: Session
        @return: identifier of each stop, by its name.
        @rtype: dict
        """
        seed_transit(session, DATA)
        session.commit()
        ids = {stop.name: stop.id for stop in session.query(Stop).all()}
        session.expunge_all()
        return ids

    @pytest.fixture
    def repository(self, session, stop_ids) -> TripRepository:
        """Repository over a database that already has the stops and the routes saved.

        @param session: in-memory database session.
        @type session: Session
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        @return: repository under test.
        @rtype: TripRepository
        """
        return TripRepository(session)

    @pytest.fixture
    def service(self, session, stop_ids) -> TripService:
        """Service over a database that already has the stops and the routes saved.

        @param session: in-memory database session.
        @type session: Session
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        @return: service under test.
        @rtype: TripService
        """
        return TripService(session)

    def find(self, repository, stop_ids, origin, destination) -> list:
        """Names of the routes that go from one stop to another.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        @param origin: name of the origin stop.
        @type origin: str
        @param destination: name of the destination stop.
        @type destination: str
        @return: names of the routes found, in the order returned.
        @rtype: list
        """
        routes = repository.find_routes_between(stop_ids[origin], stop_ids[destination])
        return [route.name for route in routes]

    def test_finds_the_routes_where_the_origin_comes_first(self, repository, stop_ids):
        """Check that every route that visits the origin before the destination is found.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        assert self.find(repository, stop_ids, "Parada A", "Parada C") == ["Ruta 1", "Ruta 3"]

    def test_does_not_find_a_route_that_visits_them_in_the_other_order(self, repository, stop_ids):
        """Check that going from C to A finds nothing, because the routes go from A to C.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        assert self.find(repository, stop_ids, "Parada C", "Parada A") == []

    def test_finds_only_the_route_that_has_both_stops(self, repository, stop_ids):
        """Check that a route that misses one of the two stops is left out.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        assert self.find(repository, stop_ids, "Parada D", "Parada E") == ["Ruta 2"]

    def test_returns_an_empty_list_when_the_stops_share_no_route(self, repository, stop_ids):
        """Check that two stops that never share a route give an empty list.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        assert self.find(repository, stop_ids, "Parada A", "Parada E") == []

    def test_returns_an_empty_list_when_origin_and_destination_are_the_same(
        self, repository, stop_ids
    ):
        """Check that the same stop as origin and destination finds no route.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        assert self.find(repository, stop_ids, "Parada B", "Parada B") == []

    def test_returns_an_empty_list_when_a_stop_does_not_exist(self, repository):
        """Check that an identifier that is not in the database gives an empty list, not an error.

        @param repository: repository under test.
        @type repository: TripRepository
        """
        assert repository.find_routes_between(9998, 9999) == []

    def test_routes_come_with_their_ordered_stops_and_bus(self, repository, stop_ids):
        """Check that the stops come in route order and that the bus is loaded.

        @param repository: repository under test.
        @type repository: TripRepository
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        route = repository.find_routes_between(stop_ids["Parada A"], stop_ids["Parada D"])[0]

        assert [stop.name for stop in route.stops] == STOPS[:4]
        assert route.bus.code == "B-1"

    def test_stops_and_bus_are_loaded_with_the_routes(self, repository, session, stop_ids):
        """Check that reading stops and bus does not run one extra query per route.

        @param repository: repository under test.
        @type repository: TripRepository
        @param session: in-memory database session.
        @type session: Session
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        statements = []
        event.listen(
            session.get_bind(),
            "before_cursor_execute",
            lambda conn, cursor, statement, parameters, context, many: statements.append(statement),
        )

        routes = repository.find_routes_between(stop_ids["Parada A"], stop_ids["Parada C"])
        queries_to_load = len(statements)
        assert all(route.stops and route.bus for route in routes)

        assert len(statements) == queries_to_load

    def test_circular_route_plans_shortest_segment_and_empty_for_same_stop(
        self, service, stop_ids
    ):
        """Check that a circular route uses the last origin before destination and returns [] when equal.

        @param service: service under test.
        @type service: TripService
        @param stop_ids: identifier of each stop, by its name.
        @type stop_ids: dict
        """
        options = service.plan_trip(stop_ids["P1"], stop_ids["P5"])

        assert len(options) == 1
        assert options[0].route_name == "Ruta Circular"
        assert options[0].stops_count == 2
        assert [step.name for step in options[0].steps] == ["P1", "P5"]
        assert service.plan_trip(stop_ids["P1"], stop_ids["P1"]) == []
