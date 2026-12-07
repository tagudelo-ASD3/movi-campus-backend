"""Tests for the transit models and the seed loader (SQLite in memory)."""

import copy

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Bus, Route, RouteStop, Stop
from app.seeds.transit import seed_transit

SAMPLE = {
    "stops": [
        {"name": "Cafetería", "latitude": 4.60, "longitude": -74.08},
        {"name": "Biblioteca", "latitude": 4.61, "longitude": -74.09},
        {"name": "Portería", "latitude": 4.62, "longitude": -74.10},
    ],
    "routes": [
        {
            "name": "Ruta 1",
            "color": "#111111",
            "schedule": {"first": "06:00", "last": "20:00"},
            "stops": ["Cafetería", "Biblioteca", "Portería"],
            "bus": {"code": "B-1", "status": "En ruta", "eta_minutes": 4},
        },
        {
            "name": "Ruta 2",
            "color": "#222222",
            "schedule": {"first": "07:00", "last": "19:00"},
            "stops": ["Biblioteca", "Cafetería"],
            "bus": {"code": "B-2", "status": "En parada", "eta_minutes": 0},
        },
    ],
}


@pytest.fixture
def session():
    """Empty in-memory database with all the tables created and foreign keys enforced.

    @return: open database session.
    @rtype: Session
    """
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        """Turn on foreign keys, which SQLite ignores by default, as MySQL enforces them.

        @param dbapi_connection: raw SQLite connection that was just opened.
        @type dbapi_connection: sqlite3.Connection
        @param connection_record: pool record of the connection (not used).
        @type connection_record: object
        """
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session
    Base.metadata.drop_all(engine)


def test_stop_name_is_normalized_automatically():
    """Check that the normalized name is filled when the stop name is set."""
    stop = Stop(name="Cafetería Principal", latitude=1.0, longitude=1.0)
    assert stop.name_normalized == "cafeteria principal"


def test_stops_that_differ_only_in_accents_or_case_are_rejected(session):
    """Check that "Cafetería" and "cafeteria" cannot both be saved as stops.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    session.add(Stop(name="Cafetería", latitude=1.0, longitude=1.0))
    session.add(Stop(name="cafeteria", latitude=2.0, longitude=2.0))
    with pytest.raises(IntegrityError):
        session.flush()


def test_seed_rejects_stops_that_differ_only_in_accents(session):
    """Check that the seed fails clearly if the file has two stops with the same normalized name.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    broken = copy.deepcopy(SAMPLE)
    broken["stops"].append({"name": "Cafeteria", "latitude": 4.63, "longitude": -74.11})
    with pytest.raises(ValueError):
        seed_transit(session, broken)


def test_seed_updates_the_name_of_an_existing_stop(session):
    """Check that seeding again with a corrected spelling updates the stop and does not duplicate it.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    changed = copy.deepcopy(SAMPLE)
    changed["stops"][0]["name"] = "CAFETERÍA"
    changed["routes"][0]["stops"][0] = "CAFETERÍA"
    changed["routes"][1]["stops"][1] = "CAFETERÍA"
    seed_transit(session, changed)
    assert session.query(Stop).count() == 3
    assert session.query(Stop).filter_by(name="CAFETERÍA").count() == 1


def test_route_keeps_stop_order(session):
    """Check that the stops of a route come back in the order of the seed.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    assert [stop.name for stop in route.stops] == ["Cafetería", "Biblioteca", "Portería"]


def test_stop_can_belong_to_several_routes(session):
    """Check that a stop used by two routes lists both of them.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    stop = session.query(Stop).filter_by(name="Biblioteca").one()
    assert sorted(route.name for route in stop.routes) == ["Ruta 1", "Ruta 2"]


def test_route_has_a_single_bus(session):
    """Check that the database rejects a second bus for the same route.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    session.add(Bus(code="OTHER", status="En ruta", route_id=route.id))
    with pytest.raises(IntegrityError):
        session.flush()


def test_deleting_a_route_deletes_its_bus_and_stop_links_but_not_its_stops(session):
    """Check that deleting a route removes its bus and its links, and keeps the stops.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    session.commit()
    route = session.query(Route).filter_by(name="Ruta 1").one()
    route_id = route.id

    session.delete(route)
    session.commit()

    assert session.query(Bus).filter_by(code="B-1").count() == 0
    assert session.query(Bus).filter_by(code="B-2").count() == 1
    assert session.query(RouteStop).filter_by(route_id=route_id).count() == 0
    assert session.query(Stop).count() == 3


def test_seed_is_idempotent(session):
    """Check that loading the same data twice does not duplicate anything.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    seed_transit(session, SAMPLE)
    assert session.query(Stop).count() == 3
    assert session.query(Route).count() == 2
    assert session.query(Bus).count() == 2


def test_seed_replaces_the_bus_of_a_route(session):
    """Check that a new bus code replaces the old bus of the route.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    seed_transit(session, SAMPLE)
    changed = copy.deepcopy(SAMPLE)
    changed["routes"][0]["bus"]["code"] = "B-9"
    seed_transit(session, changed)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    assert route.bus.code == "B-9"
    assert session.query(Bus).count() == 2


def test_seed_rejects_unknown_stop(session):
    """Check that a route that names a stop missing from ``stops`` fails with ValueError.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    broken = copy.deepcopy(SAMPLE)
    broken["routes"][0]["stops"].append("No existe")
    with pytest.raises(ValueError):
        seed_transit(session, broken)


@pytest.mark.parametrize("key", ["color", "schedule", "stops", "bus"])
def test_seed_rejects_a_route_without_a_required_key(session, key):
    """Check that a route missing a required key fails with a clear ValueError, not a KeyError.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    @param key: key removed from the first route.
    @type key: str
    """
    broken = copy.deepcopy(SAMPLE)
    del broken["routes"][0][key]
    with pytest.raises(ValueError, match=key):
        seed_transit(session, broken)


def test_seed_rejects_a_bus_without_a_code(session):
    """Check that a bus without ``code`` fails with a clear ValueError.

    @param session: in-memory database session with foreign keys enforced.
    @type session: Session
    """
    broken = copy.deepcopy(SAMPLE)
    del broken["routes"][0]["bus"]["code"]
    with pytest.raises(ValueError, match="code"):
        seed_transit(session, broken)