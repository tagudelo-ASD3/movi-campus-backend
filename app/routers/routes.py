"""Route endpoints: list the routes and get the detail of one route."""

from typing import List

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Route
from app.schemas.route import RouteResponse
from app.services.route_service import RouteService

router = APIRouter(prefix="/routes", tags=["Rutas"])


def get_route_service(db: Session = Depends(get_db)) -> RouteService:
    """Build the route service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: RouteService
    """
    return RouteService(db)


@router.get("", response_model=List[RouteResponse])
def list_routes(service: RouteService = Depends(get_route_service)) -> List[Route]:
    """List the routes with their stops, schedule and bus.

    @param service: route service of the request.
    @type service: RouteService
    @return: every route; the response_model RouteResponse keeps only its public data.
    @rtype: List[Route]
    """
    return service.list_routes()


@router.get("/{route_id}", response_model=RouteResponse)
def get_route(
    route_id: int = Path(gt=0), service: RouteService = Depends(get_route_service)
) -> Route:
    """Get one route with its stops in order, its schedule and its bus.

    @param route_id: identifier of the route.
    @type route_id: int
    @param service: route service of the request.
    @type service: RouteService
    @return: the route found.
    @rtype: Route
    @raise NotFoundException: if the route does not exist (404).
    """
    return service.get_route(route_id)
