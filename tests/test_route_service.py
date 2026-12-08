"""Unit tests for RouteService with the route repository mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import NotFoundException
from app.models import Route
from app.services.route_service import RouteService


class TestRouteService:
    """Tests for RouteService.list_routes and RouteService.get_route."""

    @pytest.fixture
    def routes(self) -> MagicMock:
        """Mocked route repository.

        @return: mock that stands for RouteRepository.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def service(self, routes) -> RouteService:
        """RouteService that uses the mocked repository.

        @param routes: mocked route repository.
        @type routes: MagicMock
        @return: service under test.
        @rtype: RouteService
        """
        with patch("app.services.route_service.RouteRepository", return_value=routes):
            return RouteService(MagicMock())

    def test_list_routes_returns_what_the_repository_finds(self, service, routes):
        """Check that the service returns every route that the repository finds.

        @param service: service under test.
        @type service: RouteService
        @param routes: mocked route repository.
        @type routes: MagicMock
        """
        found = [Route(id=1, name="Ruta 1"), Route(id=2, name="Ruta 2")]
        routes.list_all.return_value = found

        assert service.list_routes() == found

    def test_list_routes_returns_an_empty_list_when_there_are_none(self, service, routes):
        """Check that having no routes is not an error.

        @param service: service under test.
        @type service: RouteService
        @param routes: mocked route repository.
        @type routes: MagicMock
        """
        routes.list_all.return_value = []

        assert service.list_routes() == []

    def test_get_route_returns_the_route_found(self, service, routes):
        """Check that the route found by the repository is returned and the id is passed on.

        @param service: service under test.
        @type service: RouteService
        @param routes: mocked route repository.
        @type routes: MagicMock
        """
        route = Route(id=4, name="Ruta 4")
        routes.get_by_id.return_value = route

        assert service.get_route(4) is route
        routes.get_by_id.assert_called_once_with(4)

    def test_get_route_raises_not_found_when_it_does_not_exist(self, service, routes):
        """Check that a missing route raises NotFoundException with the service message.

        @param service: service under test.
        @type service: RouteService
        @param routes: mocked route repository.
        @type routes: MagicMock
        """
        routes.get_by_id.return_value = None

        with pytest.raises(NotFoundException) as error:
            service.get_route(999)

        assert error.value.message == RouteService.ROUTE_NOT_FOUND_MESSAGE
