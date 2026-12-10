"""Tests for the stops endpoint with StopService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.core.constants import MAX_NAME_LENGTH
from app.core.messages import ValidationMessage
from app.main import create_app
from app.routers.stops import get_stop_service
from app.schemas.stop import StopRouteResponse, StopSearchResponse

STOPS_URL = "/api/v1/stops"
STOP_KEYS = {"id", "name", "latitude", "longitude", "routes", "distance_meters"}
ROUTE_KEYS = {"id", "name", "color"}


def build_result(faker, distance=None) -> StopSearchResponse:
    """Build a stop found by the search, with one route, using Faker.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @param distance: distance in meters, or None when there are no coordinates.
    @type distance: Optional[int]
    @return: stop found.
    @rtype: StopSearchResponse
    """
    return StopSearchResponse(
        id=faker.random_int(min=1, max=999),
        name=faker.street_name(),
        latitude=float(faker.latitude()),
        longitude=float(faker.longitude()),
        routes=[StopRouteResponse(id=1, name=faker.word(), color=faker.hex_color())],
        distance_meters=distance,
    )


class TestStopsEndpoint:
    """Tests for GET /api/v1/stops."""

    @pytest.fixture
    def service(self) -> MagicMock:
        """Mocked StopService that finds no stops unless a test says otherwise.

        @return: mock that stands for StopService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.search_stops.return_value = []
        return mock

    @pytest.fixture
    def api(self, service) -> TestClient:
        """HTTP client of an app whose StopService is the mock.

        @param service: mocked StopService.
        @type service: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        app.dependency_overrides[get_stop_service] = lambda: service
        return TestClient(app)

    def test_returns_200_with_the_stops_and_their_routes(self, api, service, faker):
        """Check that the stops found are listed with their routes and their distance.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.search_stops.return_value = [build_result(faker, 120), build_result(faker, 450)]

        response = api.get(STOPS_URL)
        body = response.json()

        assert response.status_code == 200
        assert all(set(stop) == STOP_KEYS for stop in body)
        assert all(set(route) == ROUTE_KEYS for stop in body for route in stop["routes"])
        assert [stop["distance_meters"] for stop in body] == [120, 450]

    def test_returns_an_empty_list_when_nothing_matches(self, api):
        """Check that finding no stops answers 200 with an empty list, not an error.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.get(STOPS_URL, params={"search": "nada"})

        assert response.status_code == 200
        assert response.json() == []

    def test_without_parameters_asks_the_service_for_every_stop(self, api, service):
        """Check that no parameters reach the service as three empty values.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        """
        api.get(STOPS_URL)

        service.search_stops.assert_called_once_with(None, None, None)

    def test_sends_the_search_and_the_coordinates_to_the_service(self, api, service, faker):
        """Check that the text and the coordinates reach the service, the coordinates as numbers.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        latitude = float(faker.latitude())
        longitude = float(faker.longitude())

        params = {"search": "Cafetería", "latitude": latitude, "longitude": longitude}

        api.get(STOPS_URL, params=params)

        service.search_stops.assert_called_once_with("Cafetería", latitude, longitude)

    @pytest.mark.parametrize(
        "sent, missing",
        [("latitude", "longitude"), ("longitude", "latitude")],
    )
    def test_returns_422_when_only_one_coordinate_is_sent(self, api, service, sent, missing):
        """Check that one coordinate alone answers 422 about the missing one and skips the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        @param sent: coordinate that is sent.
        @type sent: str
        @param missing: coordinate that is not sent.
        @type missing: str
        """
        response = api.get(STOPS_URL, params={sent: 4.6})

        required = ValidationMessage.REQUIRED
        detail = {"field": missing, "code": required.code, "message": required.text}
        assert response.status_code == 422
        assert detail in response.json()["error"]["details"]
        service.search_stops.assert_not_called()

    @pytest.mark.parametrize(
        "field, value, expected",
        [
            ("latitude", 91, ValidationMessage.LESS_THAN_EQUAL),
            ("latitude", -91, ValidationMessage.GREATER_THAN_EQUAL),
            ("longitude", 181, ValidationMessage.LESS_THAN_EQUAL),
            ("longitude", -181, ValidationMessage.GREATER_THAN_EQUAL),
            ("latitude", "abc", ValidationMessage.NUMBER_PARSING),
            ("longitude", "abc", ValidationMessage.NUMBER_PARSING),
        ],
    )
    def test_returns_422_for_invalid_coordinates(self, api, service, field, value, expected):
        """Check that coordinates out of range or not numeric answer 422 and skip the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        @param field: coordinate sent with an invalid value.
        @type field: str
        @param value: invalid value.
        @type value: object
        @param expected: expected validation message for the field.
        @type expected: ValidationMessage
        """
        params = {"latitude": 4.6, "longitude": -74.0, field: value}

        response = api.get(STOPS_URL, params=params)

        details = response.json()["error"]["details"]
        assert response.status_code == 422
        assert any(d["field"] == field and d["code"] == expected.code for d in details)
        service.search_stops.assert_not_called()

    def test_accepts_the_limits_of_the_coordinates(self, api, service):
        """Check that the exact limits of latitude and longitude are valid.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        """
        response = api.get(STOPS_URL, params={"latitude": 90, "longitude": -180})

        assert response.status_code == 200
        service.search_stops.assert_called_once_with(None, 90.0, -180.0)

    def test_returns_422_when_the_search_is_too_long(self, api, service):
        """Check that a text longer than the limit answers 422 and skips the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        """
        response = api.get(STOPS_URL, params={"search": "a" * (MAX_NAME_LENGTH + 1)})

        details = response.json()["error"]["details"]
        assert response.status_code == 422
        too_long = ValidationMessage.TEXT_TOO_LONG.code
        assert any(d["field"] == "search" and d["code"] == too_long for d in details)
        service.search_stops.assert_not_called()

    def test_accepts_a_search_with_the_maximum_length(self, api, service):
        """Check the limit: a text with exactly the maximum length is accepted.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked StopService.
        @type service: MagicMock
        """
        response = api.get(STOPS_URL, params={"search": "a" * MAX_NAME_LENGTH})

        assert response.status_code == 200
        service.search_stops.assert_called_once_with("a" * MAX_NAME_LENGTH, None, None)
