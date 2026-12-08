"""Bus schemas: public data of the bus assigned to a route."""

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
