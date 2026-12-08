"""Stop schemas: public data of a bus stop."""

from pydantic import BaseModel, ConfigDict


class StopResponse(BaseModel):
    """Public data of a stop.

    @ivar id: stop identifier.
    @ivar name: name of the stop, as it is shown to the user.
    @ivar latitude: latitude of the stop.
    @ivar longitude: longitude of the stop.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    latitude: float
    longitude: float
