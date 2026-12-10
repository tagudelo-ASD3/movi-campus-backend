"""Bus service: business rules for reading the status of the buses."""

from typing import List

from sqlalchemy.orm import Session

from app.exceptions import NotFoundException
from app.models import Bus
from app.repositories.bus_repository import BusRepository


class BusService:
    """Business rules for the buses.

    The estimated arrival is the ``eta_minutes`` stored with each bus. For now that value
    is simulated: it comes from the seed data. When a GPS feed exists, this is the only
    place that has to change to calculate it from the real position.

    BUS_NOT_FOUND_MESSAGE is the message returned when the bus does not exist.

    @ivar db: database session of the request.
    @ivar buses: repository used to read buses.
    """

    BUS_NOT_FOUND_MESSAGE = "El bus no existe"

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.buses = BusRepository(db)

    def list_buses(self) -> List[Bus]:
        """List every bus with its route, its status and its estimated arrival.

        @return: the buses; empty if there are none.
        @rtype: List[Bus]
        """
        return self.buses.list_all()

    def get_bus(self, bus_id: int) -> Bus:
        """Get one bus with its route, its status and its estimated arrival.

        @param bus_id: identifier of the bus.
        @type bus_id: int
        @return: the bus found.
        @rtype: Bus
        @raise NotFoundException: if the bus does not exist.
        """
        bus = self.buses.get_by_id(bus_id)
        if bus is None:
            raise NotFoundException(self.BUS_NOT_FOUND_MESSAGE)
        return bus
