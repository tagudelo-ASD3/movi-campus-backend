"""Route schemas: public data of a route with its ordered stops and its bus."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.bus import BusResponse
from app.schemas.stop import StopResponse


class RouteResponse(BaseModel):
    """Public data of a route.

    @ivar id: route identifier.
    @ivar name: name of the route.
    @ivar color: color of the route in hexadecimal, for example "#1E4E8C".
    @ivar schedule: operating hours of the route; it is empty while the hours are not loaded.
    @ivar stops: stops of the route, in the order the bus visits them.
    @ivar bus: bus assigned to the route, or None if the route has no bus.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str
    schedule: Dict[str, Any]
    stops: List[StopResponse]
    bus: Optional[BusResponse] = None
