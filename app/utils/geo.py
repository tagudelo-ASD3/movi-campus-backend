"""Geographic helpers: pure functions to measure distances between coordinates."""

import math

from app.core.constants import EARTH_RADIUS_METERS


def haversine_meters(
    latitude_a: float, longitude_a: float, latitude_b: float, longitude_b: float
) -> float:
    """Measure the distance over the Earth surface between two points.

    It uses the haversine formula, which is precise enough for distances inside a city.

    @param latitude_a: latitude of the first point, in degrees.
    @type latitude_a: float
    @param longitude_a: longitude of the first point, in degrees.
    @type longitude_a: float
    @param latitude_b: latitude of the second point, in degrees.
    @type latitude_b: float
    @param longitude_b: longitude of the second point, in degrees.
    @type longitude_b: float
    @return: distance between the two points, in meters.
    @rtype: float
    """
    lat_a = math.radians(latitude_a)
    lat_b = math.radians(latitude_b)
    delta_lat = lat_b - lat_a
    delta_lon = math.radians(longitude_b - longitude_a)
    half_chord = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(min(1.0, half_chord)))
