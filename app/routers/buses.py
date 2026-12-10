"""Bus endpoints: list the buses and get the status of one bus."""

from typing import List

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Bus
from app.schemas.bus import BusStatusResponse
from app.services.bus_service import BusService

router = APIRouter(prefix="/buses", tags=["Buses"])


def get_bus_service(db: Session = Depends(get_db)) -> BusService:
    """Build the bus service for the current request.

    @param db: database session of the request.
    @type db: Session
    @return: service bound to the request session.
    @rtype: BusService
    """
    return BusService(db)


@router.get("", response_model=List[BusStatusResponse])
def list_buses(service: BusService = Depends(get_bus_service)) -> List[Bus]:
    """List the buses with their code, route, status and estimated arrival.

    @param service: bus service of the request.
    @type service: BusService
    @return: every bus; the response_model BusStatusResponse keeps only its public data.
    @rtype: List[Bus]
    """
    return service.list_buses()


@router.get("/{bus_id}", response_model=BusStatusResponse)
def get_bus(bus_id: int = Path(gt=0), service: BusService = Depends(get_bus_service)) -> Bus:
    """Get the status and the estimated arrival of one bus.

    @param bus_id: identifier of the bus.
    @type bus_id: int
    @param service: bus service of the request.
    @type service: BusService
    @return: the bus found.
    @rtype: Bus
    @raise NotFoundException: if the bus does not exist (404).
    """
    return service.get_bus(bus_id)
