"""Tests for the routes endpoints with RouteService mocked."""

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.exceptions import NotFoundException
from app.main import create_app
from app.models import Bus, Route, RouteStop, Stop
from app.routers.routes import get_route_service
from app.services.route_service import RouteService

ROUTES_URL = "/api/v1/routes"
ROUTE_KEYS = {"id", "name", "color", "schedule", "stops", "bus"}
STOP_KEYS = {"id", "name", "latitude", "longitude"}
BUS_KEYS = {"id", "code", "status", "eta_minutes"}
STOP_NAMES = ["Parada Calle 116", "Parada Cedritos", "Parada Alcalá"]


def build_route(route_id: int = 1, with_bus: bool = True) -> Route:
    """Build a route in memory with three stops, listed in a non-alphabetical order.

    @param route_id: identifier of the route.
    @type route_id: int
    @param with_bus: whether the route has a bus assigned.
    @type with_bus: bool
    @return: route with its stops, its schedule and, optionally, its bus.
    @rtype: Route
    """
    stops = [
        Stop(id=index, name=name, latitude=4.6 + index / 100, longitude=-74.0 - index / 100)
        for index, name in enumerate(STOP_NAMES, start=1)
    ]
    bus = Bus(id=route_id, code=f"Bus T-{route_id}", status="En ruta", eta_minutes=3)
    return Route(
        id=route_id,
        name=f"Ruta de prueba {route_id}",
        color="#1E4E8C",
        schedule={"first": "06:00", "last": "20:00"},
        stop_links=[RouteStop(position=i, stop=stop) for i, stop in enumerate(stops, start=1)],
        bus=bus if with_bus else None,
    )


class TestRoutesEndpoints:
    """Tests for GET /api/v1/routes and GET /api/v1/routes/{route_id}."""

    @pytest.fixture
    def service(self) -> MagicMock:
        """Mocked RouteService.

        @return: mock that stands for RouteService.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def api(self, service) -> TestClient:
        """HTTP client of an app whose RouteService is the mock.

        @param service: mocked RouteService.
        @type service: MagicMock
        @return: test client.
        @rtype: TestClient
        """
        app = create_app()
        app.dependency_overrides[get_route_service] = lambda: service
        return TestClient(app)

    def test_list_returns_200_with_the_routes(self, api, service):
        """Check that the list answers 200 with the public data of every route.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.list_routes.return_value = [build_route(1), build_route(2)]

        response = api.get(ROUTES_URL)
        body = response.json()

        assert response.status_code == 200
        assert [route["id"] for route in body] == [1, 2]
        assert all(set(route) == ROUTE_KEYS for route in body)

    def test_list_returns_an_empty_list_when_there_are_no_routes(self, api, service):
        """Check that having no routes answers 200 with an empty list, not an error.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.list_routes.return_value = []

        response = api.get(ROUTES_URL)

        assert response.status_code == 200
        assert response.json() == []

    def test_route_has_its_stops_in_order_and_its_bus(self, api, service):
        """Check that the stops keep their position order and the bus data is included.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.get_route.return_value = build_route(7)

        response = api.get(f"{ROUTES_URL}/7")
        body = response.json()

        assert response.status_code == 200
        assert [stop["name"] for stop in body["stops"]] == STOP_NAMES
        assert all(set(stop) == STOP_KEYS for stop in body["stops"])
        assert set(body["bus"]) == BUS_KEYS
        assert body["bus"]["eta_minutes"] == 3
        assert body["schedule"] == {"first": "06:00", "last": "20:00"}

    def test_route_without_bus_has_a_null_bus(self, api, service):
        """Check that a route with no bus answers 200 with ``bus`` as null.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.get_route.return_value = build_route(1, with_bus=False)

        response = api.get(f"{ROUTES_URL}/1")

        assert response.status_code == 200
        assert response.json()["bus"] is None

    def test_detail_asks_the_service_for_the_requested_id(self, api, service):
        """Check that the id of the URL reaches the service as an integer.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.get_route.return_value = build_route(5)

        api.get(f"{ROUTES_URL}/5")

        service.get_route.assert_called_once_with(5)

    def test_detail_returns_404_when_the_route_does_not_exist(self, api, service):
        """Check that a NotFoundException from the service answers 404 with its message.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        """
        service.get_route.side_effect = NotFoundException(RouteService.ROUTE_NOT_FOUND_MESSAGE)

        response = api.get(f"{ROUTES_URL}/999")

        assert response.status_code == 404
        assert response.json()["error"]["message"] == RouteService.ROUTE_NOT_FOUND_MESSAGE

    @pytest.mark.parametrize("route_id", ["abc", "0", "-1"])
    def test_detail_returns_422_for_an_invalid_id(self, api, service, route_id):
        """Check that an id that is not a positive integer answers 422 and skips the service.

        @param api: HTTP test client.
        @type api: TestClient
        @param service: mocked RouteService.
        @type service: MagicMock
        @param route_id: invalid value sent in the URL.
        @type route_id: str
        """
        response = api.get(f"{ROUTES_URL}/{route_id}")

        fields = [detail["field"] for detail in response.json()["error"]["details"]]
        assert response.status_code == 422
        assert "route_id" in fields
        service.get_route.assert_not_called()
