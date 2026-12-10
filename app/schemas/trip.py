"""Trip schemas: public data of one way to go from an origin stop to a destination stop."""

from typing import List, Optional

from pydantic import BaseModel

from app.schemas.bus import BusResponse
from app.schemas.stop import StopResponse


class TripOptionResponse(BaseModel):
    """A route that takes the student from the origin to the destination.

    @ivar route_id: identifier of the route.
    @ivar route_name: name of the route.
    @ivar route_color: color of the route in hexadecimal, for example "#1E4E8C".
    @ivar stops_count: number of stops of the trip, counting the origin and the destination.
    @ivar steps: stops of the trip in the order the bus visits them, step by step.
    @ivar bus: bus of the route with its estimated arrival, or None if it has no bus.
    """

    route_id: int
    route_name: str
    route_color: str
    stops_count: int
    steps: List[StopResponse]
    bus: Optional[BusResponse] = None
