"""Route service: business rules for reading routes."""

from typing import List

from sqlalchemy.orm import Session

from app.exceptions import NotFoundException
from app.models import Route
from app.repositories.route_repository import RouteRepository


class RouteService:
    """Business rules for the routes.

    ROUTE_NOT_FOUND_MESSAGE is the message returned when the route does not exist.

    @ivar db: database session of the request.
    @ivar routes: repository used to read routes.
    """

    ROUTE_NOT_FOUND_MESSAGE = "La ruta no existe"

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.routes = RouteRepository(db)

    def list_routes(self) -> List[Route]:
        """List every route with its ordered stops and its bus.

        @return: the routes; empty if there are none.
        @rtype: List[Route]
        """
        return self.routes.list_all()

    def get_route(self, route_id: int) -> Route:
        """Get one route with its ordered stops and its bus.

        @param route_id: identifier of the route.
        @type route_id: int
        @return: the route found.
        @rtype: Route
        @raise NotFoundException: if the route does not exist.
        """
        route = self.routes.get_by_id(route_id)
        if route is None:
            raise NotFoundException(self.ROUTE_NOT_FOUND_MESSAGE)
        return route
