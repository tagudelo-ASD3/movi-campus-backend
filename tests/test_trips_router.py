"""Tests for the trips endpoint with TripService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.messages import ValidationMessage
from app.main import create_app
from app.routers.trips import get_trip_service
from app.schemas.bus import BusResponse
from app.schemas.stop import StopResponse
from app.schemas.trip import TripOptionResponse

PLAN_URL = "/api/v1/trips/plan"
OPTION_KEYS = {
    "route_id",
    "route_name",
    "route_color",
    "stops_count",
    "distance_km",
    "duration_minutes",
    "steps",
    "bus",
}
STEP_KEYS = {"id", "name", "latitude", "longitude"}
BUS_KEYS = {"id", "code", "status", "eta_minutes"}


def build_option(faker) -> TripOptionResponse:
    """Build a trip option with two steps and a bus, using Faker.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: trip option.
    @rtype: TripOptionResponse
    """
    steps = [
        StopResponse(
            id=stop_id,
            name=faker.street_name(),
            latitude=float(faker.latitude()),
            longitude=float(faker.longitude()),
        )
        for stop_id in (1, 2)
    ]
    bus = BusResponse(id=1, code=faker.bothify("Bus ??-###"), status="En ruta", eta_minutes=4)
    return TripOptionResponse(
        route_id=1,
        route_name=faker.word(),
        route_color=faker.hex_color(),
        stops_count=len(steps),
        distance_km=round(faker.pyfloat(min_value=0, max_value=40), 1),
        duration_minutes=faker.random_int(min=1, max=90),
        steps=steps,
        bus=bus,
    )


class TestTripsEndpoint:
    """Tests for GET /api/v1/trips/plan."""

    @pytest.fixture
    def service(self) -> MagicMock:
        """Mocked TripService that finds no routes unless a test says otherwise.

        @return: mock that stands for TripService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.plan_trip.return_value = []
        return mock

    @pytest.fixture
    def api(self, service) -> TestClient:
        """HTTP client of an app whose TripService is the mock.

        @param service: mocked TripService.
        @type service: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        app.dependency_overrides[get_trip_service] = lambda: service
        return TestClient(app)

    def test_returns_200_with_the_options_steps_and_bus(self, api, service, faker):
        """Check that each option shows its route, its step by step and its bus.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked TripService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.plan_trip.return_value = [build_option(faker)]

        response = api.get(PLAN_URL, params={"origin_id": 1, "destination_id": 2})
        option = response.json()[0]

        assert response.status_code == 200
        assert set(option) == OPTION_KEYS
        assert all(set(step) == STEP_KEYS for step in option["steps"])
        assert set(option["bus"]) == BUS_KEYS
        assert option["stops_count"] == 2

    def test_returns_an_empty_list_when_there_are_no_routes(self, api):
        """Check that finding no route answers 200 with an empty list, not an error.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.get(PLAN_URL, params={"origin_id": 1, "destination_id": 2})

        assert response.status_code == 200
        assert response.json() == []

    def test_sends_the_identifiers_to_the_service_as_numbers(self, api, service):
        """Check that origin and destination reach the service as integers, in order.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked TripService.
        @type service: MagicMock
        """
        api.get(PLAN_URL, params={"origin_id": "3", "destination_id": "8"})

        service.plan_trip.assert_called_once_with(3, 8)

    @pytest.mark.parametrize(
        "sent, missing", [("origin_id", "destination_id"), ("destination_id", "origin_id")]
    )
    def test_returns_422_when_one_identifier_is_missing(self, api, service, sent, missing):
        """Check that a missing parameter answers 422 about it and skips the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked TripService.
        @type service: MagicMock
        @param sent: parameter that is sent.
        @type sent: str
        @param missing: parameter that is not sent.
        @type missing: str
        """
        response = api.get(PLAN_URL, params={sent: 1})

        required = ValidationMessage.REQUIRED
        detail = {"field": missing, "code": required.code, "message": required.text}
        assert response.status_code == 422
        assert detail in response.json()["error"]["details"]
        service.plan_trip.assert_not_called()

    @pytest.mark.parametrize("field", ["origin_id", "destination_id"])
    @pytest.mark.parametrize("value", [0, -1, "abc"])
    def test_returns_422_for_invalid_identifiers(self, api, service, field, value):
        """Check that zero, negative or non numeric identifiers answer 422 and skip the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked TripService.
        @type service: MagicMock
        @param field: parameter sent with an invalid value.
        @type field: str
        @param value: invalid value.
        @type value: object
        """
        params = {"origin_id": 1, "destination_id": 2, field: value}

        response = api.get(PLAN_URL, params=params)

        details = response.json()["error"]["details"]
        assert response.status_code == 422
        assert any(detail["field"] == field for detail in details)
        service.plan_trip.assert_not_called()
