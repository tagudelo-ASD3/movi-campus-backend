"""Stop repository: database access for stops with the routes that pass through them."""

from typing import List, Optional

from sqlalchemy.orm import Query, Session, selectinload

from app.models import RouteStop, Stop


class StopRepository:
    """Read stops from the database.

    Every query loads the routes of each stop together with the stops, so reading
    them later does not run one extra query per stop.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def get(self, stop_id: int) -> Optional[Stop]:
        """Find a stop by id.

        @param stop_id: identifier of the stop.
        @type stop_id: int
        @return: the stop, or None if it does not exist.
        @rtype: Optional[Stop]
        """
        return self.db.get(Stop, stop_id)

    def search_by_name(self, normalized_name: str) -> List[Stop]:
        """Find the stops whose name contains a text, ordered by name.

        The comparison is made on ``name_normalized``, so accents and capital letters
        do not matter. The characters ``%`` and ``_`` are searched as normal characters.

        @param normalized_name: text to look for, already normalized with ``normalize_text``;
            an empty text finds every stop.
        @type normalized_name: str
        @return: the stops found with their routes; empty if none matches.
        @rtype: List[Stop]
        """
        query = self._with_routes()
        if normalized_name:
            query = query.filter(Stop.name_normalized.contains(normalized_name, autoescape=True))
        return query.order_by(Stop.name_normalized).all()

    def _with_routes(self) -> Query:
        """Build a query over stops that also loads the routes that pass through them.

        The routes come ordered by id because the relationship defines that order.

        @return: query ready to be filtered and executed.
        @rtype: Query
        """
        return self.db.query(Stop).options(
            selectinload(Stop.route_links).joinedload(RouteStop.route)
        )
