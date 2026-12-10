"""Tests for the buses endpoints with BusService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.exceptions import NotFoundException
from app.main import create_app
from app.models import Bus, Route
from app.routers.buses import get_bus_service
from app.services.bus_service import BusService

BUSES_URL = "/api/v1/buses"
BUS_KEYS = {"id", "code", "status", "eta_minutes", "route"}
ROUTE_KEYS = {"id", "name", "color"}


def build_bus(bus_id: int, faker, eta=5) -> Bus:
    """Build a bus in memory with its route, using Faker.

    @param bus_id: identifier of the bus.
    @type bus_id: int
    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @param eta: minutes until the bus arrives, or None when there is no estimate.
    @type eta: Optional[int]
    @return: bus with its route.
    @rtype: Bus
    """
    route = Route(id=bus_id, name=faker.word(), color=faker.hex_color())
    return Bus(
        id=bus_id,
        code=faker.bothify("Bus ??-###"),
        status="En ruta",
        eta_minutes=eta,
        route=route,
    )


class TestBusesEndpoints:
    """Tests for GET /api/v1/buses and GET /api/v1/buses/{bus_id}."""

    @pytest.fixture
    def service(self) -> MagicMock:
        """Mocked BusService that finds no buses unless a test says otherwise.

        @return: mock that stands for BusService.
        @rtype: MagicMock
        """
        mock = MagicMock()
        mock.list_buses.return_value = []
        return mock

    @pytest.fixture
    def api(self, service) -> TestClient:
        """HTTP client of an app whose BusService is the mock.

        @param service: mocked BusService.
        @type service: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        app.dependency_overrides[get_bus_service] = lambda: service
        return TestClient(app)

    def test_list_returns_200_with_code_route_status_and_eta(self, api, service, faker):
        """Check that each bus shows its code, status, estimated arrival and route.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked BusService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.list_buses.return_value = [build_bus(1, faker), build_bus(2, faker)]

        response = api.get(BUSES_URL)
        body = response.json()

        assert response.status_code == 200
        assert len(body) == 2
        assert all(set(bus) == BUS_KEYS for bus in body)
        assert all(set(bus["route"]) == ROUTE_KEYS for bus in body)
        assert body[0]["status"] == "En ruta"
        assert body[0]["eta_minutes"] == 5

    def test_list_returns_an_empty_list_when_there_are_no_buses(self, api):
        """Check that having no buses answers 200 with an empty list, not an error.

        @param api: HTTP test client.
        @type api: TestClient
        """
        response = api.get(BUSES_URL)

        assert response.status_code == 200
        assert response.json() == []

    def test_list_shows_null_when_a_bus_has_no_estimate(self, api, service, faker):
        """Check that a bus without an estimated arrival is listed with a null eta.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked BusService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.list_buses.return_value = [build_bus(1, faker, eta=None)]

        assert api.get(BUSES_URL).json()[0]["eta_minutes"] is None

    def test_detail_returns_200_and_sends_the_id_to_the_service(self, api, service, faker):
        """Check that the id in the URL reaches the service as a number and the bus is returned.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked BusService.
        @type service: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.get_bus.return_value = build_bus(5, faker)

        response = api.get(f"{BUSES_URL}/5")

        assert response.status_code == 200
        assert set(response.json()) == BUS_KEYS
        service.get_bus.assert_called_once_with(5)

    def test_detail_returns_404_when_the_bus_does_not_exist(self, api, service):
        """Check that a NotFoundException from the service answers 404 with its message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked BusService.
        @type service: MagicMock
        """
        service.get_bus.side_effect = NotFoundException(BusService.BUS_NOT_FOUND_MESSAGE)

        response = api.get(f"{BUSES_URL}/999")

        assert response.status_code == 404
        assert response.json()["error"]["message"] == BusService.BUS_NOT_FOUND_MESSAGE

    @pytest.mark.parametrize("bus_id", ["abc", "0", "-1"])
    def test_detail_returns_422_for_an_invalid_id(self, api, service, bus_id):
        """Check that an id that is not a positive integer answers 422 and skips the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked BusService.
        @type service: MagicMock
        @param bus_id: invalid value sent in the URL.
        @type bus_id: str
        """
        response = api.get(f"{BUSES_URL}/{bus_id}")

        fields = [detail["field"] for detail in response.json()["error"]["details"]]
        assert response.status_code == 422
        assert "bus_id" in fields
        service.get_bus.assert_not_called()
