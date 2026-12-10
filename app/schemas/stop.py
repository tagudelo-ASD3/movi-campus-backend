"""Stop schemas: public data of a bus stop and of a stop found by a search."""

from typing import List, Optional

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


class StopRouteResponse(BaseModel):
    """A route that passes through a stop, with the data needed to show it in a list.

    @ivar id: route identifier.
    @ivar name: name of the route.
    @ivar color: color of the route in hexadecimal, for example "#1E4E8C".
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    color: str


class StopSearchResponse(StopResponse):
    """A stop found by the search, with the routes that pass through it.

    @ivar routes: routes that pass through the stop, ordered by route id.
    @ivar distance_meters: distance from the point sent in the search, in whole meters;
        None when the search had no coordinates.
    """

    routes: List[StopRouteResponse]
    distance_meters: Optional[int] = None
