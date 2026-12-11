"""Trip schemas: ways to go from an origin stop to a destination stop, and trips saved by a user."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.messages import ValidationMessage

from app.schemas.bus import BusResponse
from app.schemas.stop import StopResponse


class TripOptionResponse(BaseModel):
    """A route that takes the student from the origin to the destination.

    @ivar route_id: identifier of the route.
    @ivar route_name: name of the route.
    @ivar route_color: color of the route in hexadecimal, for example "#1E4E8C".
    @ivar stops_count: number of stops of the trip, counting the origin and the destination.
    @ivar distance_km: distance between the stops of the trip, in kilometers with one decimal.
    @ivar duration_minutes: estimated minutes on the bus, from the origin to the destination.
    @ivar steps: stops of the trip in the order the bus visits them, step by step.
    @ivar bus: bus of the route with its estimated arrival, or None if it has no bus.
    """

    route_id: int
    route_name: str
    route_color: str
    stops_count: int
    distance_km: float
    duration_minutes: int
    steps: List[StopResponse]
    bus: Optional[BusResponse] = None


class TripRequest(BaseModel):
    """Origin and destination of a trip that a user saves as favorite or as recent.

    @ivar origin_id: identifier of the stop where the trip starts.
    @ivar destination_id: identifier of the stop where the trip ends.
    """

    origin_id: int = Field(gt=0)
    destination_id: int = Field(gt=0)

    @model_validator(mode="after")
    def check_different_stops(self) -> "TripRequest":
        """Reject a trip that starts and ends at the same stop.

        @return: the same request.
        @rtype: TripRequest
        @raise PydanticCustomError: SAME_STOP if both identifiers are equal.
        """
        if self.origin_id == self.destination_id:
            raise ValidationMessage.SAME_STOP.error()
        return self


class SavedTripResponse(BaseModel):
    """A trip saved by the user, with both stops.

    @ivar id: identifier of the favorite or of the recent trip.
    @ivar origin: stop where the trip starts.
    @ivar destination: stop where the trip ends.
    @ivar saved_at: date and time when it was saved.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    origin: StopResponse
    destination: StopResponse
    saved_at: datetime
