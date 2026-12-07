"""Tests for the transit seed file: its structure and that it loads into the database."""

import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Bus, Route, Stop
from app.seeds.transit import DATA_FILE, seed_transit


@pytest.fixture(scope="module")
def data() -> dict:
    """Content of the seed file.

    @return: the parsed ``transit.json``.
    @rtype: dict
    """
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


@pytest.fixture
def session():
    """Empty in-memory database with all the tables created.

    @return: open database session.
    @rtype: Session
    """
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session
    Base.metadata.drop_all(engine)


class TestTransitSeedFile:
    """Tests for the structure of ``app/seeds/data/transit.json``."""

    def test_file_exists(self):
        """Check that the seed file is in the repository."""
        assert DATA_FILE.is_file()

    def test_stop_names_are_unique(self, data):
        """Check that no two stops share the same name.

        @param data: content of the seed file.
        @type data: dict
        """
        names = [stop["name"] for stop in data["stops"]]
        assert len(names) == len(set(names))

    def test_stop_coordinates_are_valid(self, data):
        """Check that every stop has a latitude and a longitude inside the valid range.

        @param data: content of the seed file.
        @type data: dict
        """
        for stop in data["stops"]:
            assert -90 <= stop["latitude"] <= 90, stop["name"]
            assert -180 <= stop["longitude"] <= 180, stop["name"]

    def test_routes_only_use_existing_stops(self, data):
        """Check that every stop named by a route is defined in ``stops``.

        @param data: content of the seed file.
        @type data: dict
        """
        known = {stop["name"] for stop in data["stops"]}
        for route in data["routes"]:
            assert set(route["stops"]) <= known, route["name"]

    def test_routes_have_at_least_two_stops(self, data):
        """Check that a route can be used to travel from one stop to another.

        @param data: content of the seed file.
        @type data: dict
        """
        for route in data["routes"]:
            assert len(route["stops"]) >= 2, route["name"]

    def test_route_names_and_bus_codes_are_unique(self, data):
        """Check that route names and bus codes are not repeated.

        @param data: content of the seed file.
        @type data: dict
        """
        names = [route["name"] for route in data["routes"]]
        codes = [route["bus"]["code"] for route in data["routes"]]
        assert len(names) == len(set(names))
        assert len(codes) == len(set(codes))


class TestTransitSeedLoading:
    """Tests that the seed file loads into the database."""

    def test_seed_file_loads_without_errors(self, session, data):
        """Check that every stop, route and bus of the file is saved, with the stop order kept.

        @param session: in-memory database session.
        @type session: Session
        @param data: content of the seed file.
        @type data: dict
        """
        seed_transit(session, data)

        assert session.query(Stop).count() == len(data["stops"])
        assert session.query(Route).count() == len(data["routes"])
        assert session.query(Bus).count() == len(data["routes"])
        for item in data["routes"]:
            route = session.query(Route).filter_by(name=item["name"]).one()
            assert [stop.name for stop in route.stops] == item["stops"]
            assert route.bus.code == item["bus"]["code"]