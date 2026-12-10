"""Bus repository: database access for buses with their route."""

from typing import List, Optional

from sqlalchemy.orm import Query, Session, joinedload

from app.models import Bus


class BusRepository:
    """Read buses from the database.

    Every query loads the route together with the bus, so reading it later does not run
    one extra query per bus.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def list_all(self) -> List[Bus]:
        """Find every bus, ordered by id.

        @return: the buses with their route; empty if there are none.
        @rtype: List[Bus]
        """
        return self._with_route().order_by(Bus.id).all()

    def get_by_id(self, bus_id: int) -> Optional[Bus]:
        """Find a bus by id.

        @param bus_id: identifier of the bus.
        @type bus_id: int
        @return: the bus with its route, or None if it does not exist.
        @rtype: Optional[Bus]
        """
        return self._with_route().filter(Bus.id == bus_id).one_or_none()

    def _with_route(self) -> Query:
        """Build a query over buses that also loads their route.

        @return: query ready to be filtered and executed.
        @rtype: Query
        """
        return self.db.query(Bus).options(joinedload(Bus.route))
