"""Tests for RouteRepository against a real database (SQLite in memory)."""

import pytest
from sqlalchemy import event

from app.models import Route
from app.repositories.route_repository import RouteRepository
from app.seeds.transit import seed_transit

DATA = {
    "stops": [
        {"name": "Parada A", "latitude": 4.60, "longitude": -74.08},
        {"name": "Parada B", "latitude": 4.61, "longitude": -74.09},
        {"name": "Parada C", "latitude": 4.62, "longitude": -74.10},
    ],
    "routes": [
        {
            "name": "Ruta 1",
            "color": "#111111",
            "schedule": {"first": "06:00", "last": "20:00"},
            "stops": ["Parada A", "Parada B", "Parada C"],
            "bus": {"code": "B-1", "status": "En ruta", "eta_minutes": 2},
        },
        {
            "name": "Ruta 2",
            "color": "#222222",
            "schedule": {},
            "stops": ["Parada C", "Parada A"],
            "bus": {"code": "B-2", "status": "En ruta", "eta_minutes": 4},
        },
    ],
}


class TestRouteRepository:
    """Tests for RouteRepository.list_all and RouteRepository.get_by_id."""

    @pytest.fixture
    def repository(self, session) -> RouteRepository:
        """Repository over a database that already has two routes saved and nothing in memory.

        The session is cleared after saving, so every read really goes to the database.

        @param session: in-memory database session.
        @type session: Session
        @return: repository under test.
        @rtype: RouteRepository
        """
        seed_transit(session, DATA)
        session.commit()
        session.expunge_all()
        return RouteRepository(session)

    def test_list_all_returns_every_route_ordered_by_id(self, repository):
        """Check that every route is returned, from the first id to the last.

        @param repository: repository under test.
        @type repository: RouteRepository
        """
        routes = repository.list_all()

        assert [route.name for route in routes] == ["Ruta 1", "Ruta 2"]

    def test_list_all_returns_an_empty_list_without_routes(self, session):
        """Check that an empty database gives an empty list.

        @param session: in-memory database session.
        @type session: Session
        """
        assert RouteRepository(session).list_all() == []

    def test_stops_come_ordered_by_position_not_by_name(self, repository):
        """Check that the stops follow the route order even when it is not alphabetical.

        @param repository: repository under test.
        @type repository: RouteRepository
        """
        route = repository.get_by_id(2)

        assert [stop.name for stop in route.stops] == ["Parada C", "Parada A"]

    def test_get_by_id_returns_the_route_with_its_bus(self, repository):
        """Check that the route found has its data, its schedule and its bus.

        @param repository: repository under test.
        @type repository: RouteRepository
        """
        route = repository.get_by_id(1)

        assert route.name == "Ruta 1"
        assert route.schedule == {"first": "06:00", "last": "20:00"}
        assert (route.bus.code, route.bus.eta_minutes) == ("B-1", 2)

    def test_get_by_id_returns_none_when_it_does_not_exist(self, repository):
        """Check that an unknown id gives None.

        @param repository: repository under test.
        @type repository: RouteRepository
        """
        assert repository.get_by_id(999) is None

    def test_route_without_bus_has_none(self, repository, session):
        """Check that a route with no bus is returned with ``bus`` as None.

        @param repository: repository under test.
        @type repository: RouteRepository
        @param session: in-memory database session.
        @type session: Session
        """
        route = Route(name="Ruta sin bus", color="#000000", schedule={})
        session.add(route)
        session.commit()
        route_id = route.id
        session.expunge_all()

        assert repository.get_by_id(route_id).bus is None

    def test_stops_and_bus_are_loaded_with_the_routes(self, repository, session):
        """Check that reading the stops and the bus does not run one extra query per route.

        @param repository: repository under test.
        @type repository: RouteRepository
        @param session: in-memory database session.
        @type session: Session
        """
        statements = []
        event.listen(
            session.get_bind(),
            "before_cursor_execute",
            lambda conn, cursor, statement, parameters, context, many: statements.append(statement),
        )

        routes = repository.list_all()
        queries_to_load = len(statements)
        assert all(route.stops and route.bus is not None for route in routes)

        assert len(statements) == queries_to_load
