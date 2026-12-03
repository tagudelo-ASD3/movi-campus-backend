"""Tests for the transit models and the seed loader (SQLite in memory)."""

import copy

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Bus, Route, Stop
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
    """Empty in-memory database with all the tables created."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session
    Base.metadata.drop_all(engine)


def test_stop_name_is_normalized_automatically(session):
    stop = Stop(name="Cafetería Principal", latitude=1.0, longitude=1.0)
    assert stop.name_normalized == "cafeteria principal"


def test_route_keeps_stop_order(session):
    seed_transit(session, SAMPLE)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    assert [stop.name for stop in route.stops] == ["Cafetería", "Biblioteca", "Portería"]


def test_stop_can_belong_to_several_routes(session):
    seed_transit(session, SAMPLE)
    stop = session.query(Stop).filter_by(name="Biblioteca").one()
    assert sorted(route.name for route in stop.routes) == ["Ruta 1", "Ruta 2"]


def test_route_has_a_single_bus(session):
    seed_transit(session, SAMPLE)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    session.add(Bus(code="OTHER", status="En ruta", route_id=route.id))
    with pytest.raises(IntegrityError):
        session.flush()


def test_seed_is_idempotent(session):
    seed_transit(session, SAMPLE)
    seed_transit(session, SAMPLE)
    assert session.query(Stop).count() == 3
    assert session.query(Route).count() == 2
    assert session.query(Bus).count() == 2


def test_seed_replaces_the_bus_of_a_route(session):
    seed_transit(session, SAMPLE)
    changed = copy.deepcopy(SAMPLE)
    changed["routes"][0]["bus"]["code"] = "B-9"
    seed_transit(session, changed)
    route = session.query(Route).filter_by(name="Ruta 1").one()
    assert route.bus.code == "B-9"
    assert session.query(Bus).count() == 2


def test_seed_rejects_unknown_stop(session):
    broken = copy.deepcopy(SAMPLE)
    broken["routes"][0]["stops"].append("No existe")
    with pytest.raises(ValueError):
        seed_transit(session, broken)
