"""Transit seed: loads stops, routes, buses and stop order from a JSON file."""

import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Bus, Route, RouteStop, Stop
from app.utils.text import normalize_text

DATA_FILE = Path(__file__).parent / "data" / "transit.json"


def seed_transit(session: Session, data: dict) -> None:
    """Insert or update stops, routes and buses. Safe to run several times.

    The function does not commit: the caller decides when to confirm the changes.

    @param session: open database session.
    @type session: Session
    @param data: dict with the keys ``stops`` and ``routes`` (see ``data/transit.json``).
    @type data: dict
    @raise ValueError: if a stop, route or bus is missing a required key, if two stops
        have the same name once accents and case are ignored, or if a route references a
        stop name that is not in ``stops``.
    """
    stops_by_name = {}
    seen_names = set()
    for item in data["stops"]:
        _require_keys(item, ("name", "latitude", "longitude"), "A stop")
        normalized = normalize_text(item["name"])
        if normalized in seen_names:
            raise ValueError(f"Stop '{item['name']}' repeats another stop name (ignoring accents and case)")
        seen_names.add(normalized)

        stop = session.query(Stop).filter_by(name_normalized=normalized).one_or_none()
        if stop is None:
            stop = Stop()
            session.add(stop)
        stop.name = item["name"]
        stop.latitude = item["latitude"]
        stop.longitude = item["longitude"]
        stops_by_name[item["name"]] = stop

    for item in data["routes"]:
        _require_keys(
            item, ("name", "color", "schedule", "stops", "bus"), f"Route '{item.get('name', '?')}'"
        )
        route = session.query(Route).filter_by(name=item["name"]).one_or_none()
        if route is None:
            route = Route(name=item["name"], color=item["color"], schedule=item["schedule"])
            session.add(route)
        route.color = item["color"]
        route.schedule = item["schedule"]
        session.flush()

        # Old links are deleted and flushed first, otherwise the unique
        # (route_id, position) constraint can fail when re-seeding.
        route.stop_links.clear()
        session.flush()
        for position, stop_name in enumerate(item["stops"], start=1):
            if stop_name not in stops_by_name:
                raise ValueError(f"Route '{item['name']}' uses an unknown stop: '{stop_name}'")
            route.stop_links.append(RouteStop(position=position, stop=stops_by_name[stop_name]))

        _seed_bus(session, route, item["bus"])

    session.flush()


def _require_keys(item: dict, keys: tuple, label: str) -> None:
    """Check that a seed item has every required key.

    @param item: dict read from the seed file.
    @type item: dict
    @param keys: keys that must be present.
    @type keys: tuple
    @param label: what the item is, used in the error message.
    @type label: str
    @raise ValueError: if one or more keys are missing.
    """
    missing = [key for key in keys if key not in item]
    if missing:
        raise ValueError(f"{label} is missing: {', '.join(missing)}")


def _seed_bus(session: Session, route: Route, bus_data: dict) -> None:
    """Create or update the single bus of a route.

    @param session: open database session.
    @type session: Session
    @param route: route that owns the bus.
    @type route: Route
    @param bus_data: dict with ``code``, ``status`` and optionally ``eta_minutes``.
    @type bus_data: dict
    @raise ValueError: if ``code`` or ``status`` is missing.
    """
    _require_keys(bus_data, ("code", "status"), f"The bus of route '{route.name}'")
    if route.bus is not None and route.bus.code != bus_data["code"]:
        session.delete(route.bus)
        session.flush()
        session.expire(route, ["bus"])

    bus = session.query(Bus).filter_by(code=bus_data["code"]).one_or_none()
    if bus is None:
        bus = Bus(code=bus_data["code"])
        session.add(bus)
    bus.status = bus_data["status"]
    bus.eta_minutes = bus_data.get("eta_minutes")
    bus.route = route


def main() -> None:
    """Read ``data/transit.json`` and load it into the configured database."""
    from app.core.database import SessionLocal

    data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    with SessionLocal() as session:
        seed_transit(session, data)
        session.commit()


if __name__ == "__main__":
    main()