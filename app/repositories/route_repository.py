"""Route repository: database access for routes with their stops and bus."""

from typing import List, Optional

from sqlalchemy.orm import Query, Session, joinedload, selectinload

from app.models import Route, RouteStop


class RouteRepository:
    """Read routes from the database.

    Every query loads the stops and the bus together with the routes, so reading
    them later does not run one extra query per route.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def list_all(self) -> List[Route]:
        """Find every route, ordered by id.

        @return: the routes with their ordered stops and their bus; empty if there are none.
        @rtype: List[Route]
        """
        return self._with_relations().order_by(Route.id).all()

    def get_by_id(self, route_id: int) -> Optional[Route]:
        """Find a route by id.

        @param route_id: identifier of the route.
        @type route_id: int
        @return: the route with its ordered stops and its bus, or None if it does not exist.
        @rtype: Optional[Route]
        """
        return self._with_relations().filter(Route.id == route_id).one_or_none()

    def _with_relations(self) -> Query:
        """Build a query over routes that also loads their stops and bus.

        The stops come ordered by position because the relationship defines that order.

        @return: query ready to be filtered and executed.
        @rtype: Query
        """
        return self.db.query(Route).options(
            selectinload(Route.stop_links).joinedload(RouteStop.stop),
            joinedload(Route.bus),
        )
