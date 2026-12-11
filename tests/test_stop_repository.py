"""Tests for StopRepository against a real database (SQLite in memory)."""

import pytest
from sqlalchemy import event

from app.models import Stop
from app.repositories.stop_repository import StopRepository
from app.seeds.transit import seed_transit

DATA = {
    "stops": [
        {"name": "Parada Usaquén Centro", "latitude": 4.694, "longitude": -74.026},
        {"name": "Parada Cafetería", "latitude": 4.675, "longitude": -74.048},
        {"name": "Parada Calle 100", "latitude": 4.668, "longitude": -74.055},
        {"name": "Parada Biblioteca", "latitude": 4.682, "longitude": -74.045},
    ],
    "routes": [
        {
            "name": "Ruta 1",
            "color": "#111111",
            "schedule": {},
            "stops": ["Parada Usaquén Centro", "Parada Calle 100", "Parada Biblioteca"],
            "bus": {"code": "B-1", "status": "En ruta", "eta_minutes": 2},
        },
        {
            "name": "Ruta 2",
            "color": "#222222",
            "schedule": {},
            "stops": ["Parada Calle 100", "Parada Cafetería"],
            "bus": {"code": "B-2", "status": "En ruta", "eta_minutes": 4},
        },
    ],
}


class TestStopRepository:
    """Tests for StopRepository.search_by_name and get."""

    @pytest.fixture
    def repository(self, session) -> StopRepository:
        """Repository over a database that already has four stops saved and nothing in memory.

        The session is cleared after saving, so every read really goes to the database.

        @param session: in-memory database session.
        @type session: Session
        @return: repository under test.
        @rtype: StopRepository
        """
        seed_transit(session, DATA)
        session.commit()
        session.expunge_all()
        return StopRepository(session)

    def test_empty_text_returns_every_stop_ordered_by_name(self, repository):
        """Check that an empty text finds all the stops, in alphabetical order without accents.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        stops = repository.search_by_name("")

        assert [stop.name for stop in stops] == [
            "Parada Biblioteca",
            "Parada Cafetería",
            "Parada Calle 100",
            "Parada Usaquén Centro",
        ]

    def test_finds_a_stop_with_accents_using_text_without_them(self, repository):
        """Check that "cafeteria" finds "Parada Cafetería".

        @param repository: repository under test.
        @type repository: StopRepository
        """
        stops = repository.search_by_name("cafeteria")

        assert [stop.name for stop in stops] == ["Parada Cafetería"]

    def test_finds_a_stop_by_a_part_of_its_name(self, repository):
        """Check that a piece of the name, not only its start, is enough.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        stops = repository.search_by_name("centro")

        assert [stop.name for stop in stops] == ["Parada Usaquén Centro"]

    def test_returns_an_empty_list_when_nothing_matches(self, repository):
        """Check that a text that matches no stop gives an empty list.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        assert repository.search_by_name("no existe") == []

    @pytest.mark.parametrize("text", ["%", "_"])
    def test_wildcard_characters_are_searched_as_normal_characters(self, repository, text):
        """Check that ``%`` and ``_`` do not work as SQL wildcards.

        @param repository: repository under test.
        @type repository: StopRepository
        @param text: character that is a wildcard in a SQL LIKE.
        @type text: str
        """
        assert repository.search_by_name(text) == []

    def test_each_stop_has_the_routes_that_pass_through_it(self, repository):
        """Check that a shared stop lists both routes, ordered by route id.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        shared = repository.search_by_name("calle 100")[0]
        single = repository.search_by_name("cafeteria")[0]

        assert [route.name for route in shared.routes] == ["Ruta 1", "Ruta 2"]
        assert [route.name for route in single.routes] == ["Ruta 2"]

    def test_stop_without_routes_has_an_empty_list(self, repository, session):
        """Check that a stop that no route uses is returned with no routes.

        @param repository: repository under test.
        @type repository: StopRepository
        @param session: in-memory database session.
        @type session: Session
        """
        session.add(Stop(name="Parada Suelta", latitude=4.6, longitude=-74.0))
        session.commit()
        session.expunge_all()

        stop = repository.search_by_name("suelta")[0]

        assert stop.routes == []

    def test_routes_are_loaded_with_the_stops(self, repository, session):
        """Check that reading the routes does not run one extra query per stop.

        @param repository: repository under test.
        @type repository: StopRepository
        @param session: in-memory database session.
        @type session: Session
        """
        statements = []
        event.listen(
            session.get_bind(),
            "before_cursor_execute",
            lambda conn, cursor, statement, parameters, context, many: statements.append(statement),
        )

        stops = repository.search_by_name("")
        queries_to_load = len(statements)
        assert all(stop.routes for stop in stops)

        assert len(statements) == queries_to_load

    def test_get_finds_a_stop_by_id(self, repository):
        """Check that get returns the stop with that id.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        stop = repository.search_by_name("biblioteca")[0]

        assert repository.get(stop.id).name == "Parada Biblioteca"

    def test_get_returns_none_when_the_stop_does_not_exist(self, repository):
        """Check that a missing id is not an error in the repository.

        @param repository: repository under test.
        @type repository: StopRepository
        """
        assert repository.get(9999) is None
