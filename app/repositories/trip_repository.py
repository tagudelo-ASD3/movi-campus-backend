"""Trip repository: database access to find the routes that join two stops."""

from typing import List

from sqlalchemy.orm import Session, aliased, joinedload, selectinload

from app.models import Route, RouteStop


class TripRepository:
    """Read from the database the routes that go from one stop to another.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def find_routes_between(self, origin_id: int, destination_id: int) -> List[Route]:
        """Find the routes where the origin stop comes before the destination stop.

        The routes come with their ordered stops and their bus, so the service can read
        them without running one extra query per route.

        @param origin_id: identifier of the origin stop.
        @type origin_id: int
        @param destination_id: identifier of the destination stop.
        @type destination_id: int
        @return: the routes ordered by id; empty if no route fits.
        @rtype: List[Route]
        """
        origin = aliased(RouteStop)
        destination = aliased(RouteStop)
        return (
            self.db.query(Route)
            .join(origin, origin.route_id == Route.id)
            .join(destination, destination.route_id == Route.id)
            .filter(
                origin.stop_id == origin_id,
                destination.stop_id == destination_id,
                origin.position < destination.position,
            )
            .options(
                selectinload(Route.stop_links).joinedload(RouteStop.stop),
                joinedload(Route.bus),
            )
            .order_by(Route.id)
            .all()
        )
