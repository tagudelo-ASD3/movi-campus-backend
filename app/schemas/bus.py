"""Bus schemas: public data of a bus, alone or with the route it serves."""

from typing import Optional

from pydantic import BaseModel, ConfigDict


class BusResponse(BaseModel):
    """Public data of a bus.

    @ivar id: bus identifier.
    @ivar code: code shown to the user, for example "Bus AN-101".
    @ivar status: current state of the bus, in Spanish as the frontend shows it.
    @ivar eta_minutes: estimated minutes until the bus arrives; None when there is no estimate.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    status: str
    eta_minutes: Optional[int] = None


class BusRouteResponse(BaseModel):
    """Summary of the route a bus serves.

    @ivar id: route identifier.
    @ivar name: name of the route.
    @ivar color: color of the route in hexadecimal, for example "#1E4E8C".
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str


class BusStatusResponse(BusResponse):
    """Status of a bus together with the route it serves.

    @ivar route: route of the bus.
    """

    route: BusRouteResponse
