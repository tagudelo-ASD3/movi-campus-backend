"""Tests for BusRepository against a real database (SQLite in memory)."""

import pytest
from sqlalchemy import event

from app.models import Bus
from app.repositories.bus_repository import BusRepository
from app.seeds.transit import seed_transit

DATA = {
    "stops": [
        {"name": "Parada A", "latitude": 4.60, "longitude": -74.08},
        {"name": "Parada B", "latitude": 4.61, "longitude": -74.09},
    ],
    "routes": [
        {
            "name": "Ruta 1",
            "color": "#111111",
            "schedule": {},
            "stops": ["Parada A", "Parada B"],
            "bus": {"code": "B-1", "status": "En ruta", "eta_minutes": 2},
        },
        {
            "name": "Ruta 2",
            "color": "#222222",
            "schedule": {},
            "stops": ["Parada B", "Parada A"],
            "bus": {"code": "B-2", "status": "En parada", "eta_minutes": 0},
        },
    ],
}


class TestBusRepository:
    """Tests for BusRepository.list_all and BusRepository.get_by_id."""

    @pytest.fixture
    def repository(self, session) -> BusRepository:
        """Repository over a database that already has two buses saved and nothing in memory.

        The session is cleared after saving, so every read really goes to the database.

        @param session: in-memory database session.
        @type session: Session
        @return: repository under test.
        @rtype: BusRepository
        """
        seed_transit(session, DATA)
        session.commit()
        session.expunge_all()
        return BusRepository(session)

    def test_list_all_returns_every_bus_ordered_by_id(self, repository):
        """Check that every bus is returned, from the first id to the last.

        @param repository: repository under test.
        @type repository: BusRepository
        """
        buses = repository.list_all()

        assert [bus.code for bus in buses] == ["B-1", "B-2"]

    def test_list_all_returns_an_empty_list_when_there_are_no_buses(self, session):
        """Check that an empty database gives an empty list, not an error.

        @param session: in-memory database session.
        @type session: Session
        """
        assert BusRepository(session).list_all() == []

    def test_each_bus_comes_with_its_status_eta_and_route(self, repository):
        """Check that the status, the estimated arrival and the route are read.

        @param repository: repository under test.
        @type repository: BusRepository
        """
        bus = repository.list_all()[1]

        assert (bus.status, bus.eta_minutes) == ("En parada", 0)
        assert bus.route.name == "Ruta 2"

    def test_get_by_id_returns_the_bus_with_its_route(self, repository):
        """Check that one bus is found by its id, with its route.

        @param repository: repository under test.
        @type repository: BusRepository
        """
        first_id = repository.list_all()[0].id

        bus = repository.get_by_id(first_id)

        assert (bus.code, bus.route.name) == ("B-1", "Ruta 1")

    def test_get_by_id_returns_none_when_the_bus_does_not_exist(self, repository):
        """Check that an id that is not in the database gives None.

        @param repository: repository under test.
        @type repository: BusRepository
        """
        assert repository.get_by_id(9999) is None

    def test_routes_are_loaded_with_the_buses(self, repository, session):
        """Check that reading the route of every bus does not run one extra query per bus.

        @param repository: repository under test.
        @type repository: BusRepository
        @param session: in-memory database session.
        @type session: Session
        """
        statements = []
        event.listen(
            session.get_bind(),
            "before_cursor_execute",
            lambda conn, cursor, statement, parameters, context, many: statements.append(statement),
        )

        buses = repository.list_all()
        queries_to_load = len(statements)
        assert all(bus.route.name for bus in buses)

        assert len(statements) == queries_to_load
        assert isinstance(buses[0], Bus)
