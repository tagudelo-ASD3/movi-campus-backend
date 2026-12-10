"""Tests for the distance function in app.utils.geo."""

import pytest

from app.utils.geo import haversine_meters


class TestHaversineMeters:
    """Tests for haversine_meters."""

    def test_same_point_is_zero_meters(self):
        """Check that the distance from a point to itself is 0."""
        assert haversine_meters(4.668, -74.055, 4.668, -74.055) == 0

    @pytest.mark.parametrize(
        "latitude_b, longitude_b",
        [(1.0, 0.0), (0.0, 1.0)],
    )
    def test_one_degree_at_the_equator_is_about_111_kilometers(self, latitude_b, longitude_b):
        """Check that one degree of latitude, or of longitude on the equator, is about 111195 m.

        @param latitude_b: latitude of the second point.
        @type latitude_b: float
        @param longitude_b: longitude of the second point.
        @type longitude_b: float
        """
        meters = haversine_meters(0.0, 0.0, latitude_b, longitude_b)

        assert meters == pytest.approx(111195, abs=1)

    def test_distance_is_the_same_in_both_directions(self):
        """Check that going from A to B measures the same as going from B to A."""
        forward = haversine_meters(4.668, -74.055, 4.694, -74.026)
        backward = haversine_meters(4.694, -74.026, 4.668, -74.055)

        assert forward == pytest.approx(backward)

    def test_known_distance_between_two_stops_in_bogota(self):
        """Check a short real distance: Calle 100 to Calle 106 is about 1242 m (1% margin)."""
        meters = haversine_meters(4.668, -74.055, 4.678, -74.05)

        assert meters == pytest.approx(1242, rel=0.01)
