"""Trip service: business rules to plan a trip from an origin to a destination."""

import math
from typing import List

from sqlalchemy.orm import Session

from app.core.constants import AVERAGE_BUS_SPEED_KMH, STOP_DWELL_MINUTES
from app.models import Route, Stop
from app.repositories.trip_repository import TripRepository
from app.schemas.bus import BusResponse
from app.schemas.stop import StopResponse
from app.schemas.trip import TripOptionResponse
from app.utils.geo import haversine_meters


class TripService:
    """Business rules to plan a trip.

    @ivar db: database session of the request.
    @ivar trips: repository used to find the routes between two stops.
    """

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.trips = TripRepository(db)

    def plan_trip(self, origin_id: int, destination_id: int) -> List[TripOptionResponse]:
        """Plan the ways to go from the origin stop to the destination stop.

        Each route keeps only the stops from the origin to the destination, both included.
        The options come with the fewest stops first; routes with the same number of stops
        keep the order of their id.

        @param origin_id: identifier of the origin stop.
        @type origin_id: int
        @param destination_id: identifier of the destination stop.
        @type destination_id: int
        @return: the trip options; empty if no route goes from the origin to the destination.
        @rtype: List[TripOptionResponse]
        """
        if origin_id == destination_id:
            return []

        routes = self.trips.find_routes_between(origin_id, destination_id)
        options = [self._build_option(route, origin_id, destination_id) for route in routes]
        options.sort(key=lambda option: option.stops_count)
        return options

    @staticmethod
    def _build_option(route: Route, origin_id: int, destination_id: int) -> TripOptionResponse:
        """Cut a route to the shortest part between the origin and the destination.

        @param route: route with its ordered stop links and its bus.
        @type route: Route
        @param origin_id: identifier of the origin stop.
        @type origin_id: int
        @param destination_id: identifier of the destination stop.
        @type destination_id: int
        @return: the trip option for that route.
        @rtype: TripOptionResponse
        """
        links = route.stop_links
        best_slice = []
        last_origin = None

        for i, link in enumerate(links):
            if link.stop.id == origin_id:
                last_origin = i
            elif link.stop.id == destination_id and last_origin is not None:
                candidate = links[last_origin : i + 1]
                if not best_slice or len(candidate) < len(best_slice):
                    best_slice = candidate

        stops = [link.stop for link in best_slice]
        steps = [StopResponse.model_validate(stop) for stop in stops]
        bus = BusResponse.model_validate(route.bus) if route.bus is not None else None
        distance_km = TripService._distance_km(stops)
        return TripOptionResponse(
            route_id=route.id,
            route_name=route.name,
            route_color=route.color,
            stops_count=len(steps),
            distance_km=round(distance_km, 1),
            duration_minutes=TripService._duration_minutes(distance_km, len(steps)),
            steps=steps,
            bus=bus,
        )

    @staticmethod
    def _distance_km(stops: List[Stop]) -> float:
        """Add up the distance between each stop of the trip and the next one.

        @param stops: stops of the trip in the order the bus visits them.
        @type stops: List[Stop]
        @return: distance of the trip, in kilometers.
        @rtype: float
        """
        meters = sum(
            haversine_meters(a.latitude, a.longitude, b.latitude, b.longitude)
            for a, b in zip(stops, stops[1:])
        )
        return meters / 1000

    @staticmethod
    def _duration_minutes(distance_km: float, stops_count: int) -> int:
        """Estimate the minutes on the bus: the ride at the average speed plus the stops in between.

        @param distance_km: distance of the trip, in kilometers.
        @type distance_km: float
        @param stops_count: number of stops of the trip, counting the origin and the destination.
        @type stops_count: int
        @return: whole minutes, rounded up; at least one for any trip.
        @rtype: int
        """
        ride = distance_km / AVERAGE_BUS_SPEED_KMH * 60
        stops_between = max(stops_count - 2, 0)
        return max(1, math.ceil(ride + stops_between * STOP_DWELL_MINUTES))
