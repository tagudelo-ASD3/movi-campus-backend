"""Unit tests for BusService with the bus repository mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.exceptions import NotFoundException
from app.models import Bus
from app.services.bus_service import BusService


class TestBusService:
    """Tests for BusService.list_buses and BusService.get_bus."""

    @pytest.fixture
    def buses(self) -> MagicMock:
        """Mocked bus repository.

        @return: mock that stands for BusRepository.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def service(self, buses) -> BusService:
        """BusService that uses the mocked repository.

        @param buses: mocked bus repository.
        @type buses: MagicMock
        @return: service under test.
        @rtype: BusService
        """
        with patch("app.services.bus_service.BusRepository", return_value=buses):
            return BusService(MagicMock())

    def test_list_buses_returns_what_the_repository_finds(self, service, buses, faker):
        """Check that the service returns every bus that the repository finds.

        @param service: service under test.
        @type service: BusService
        @param buses: mocked bus repository.
        @type buses: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        found = [Bus(id=1, code=faker.bothify("Bus ??-###")), Bus(id=2, code=faker.bothify("??-1"))]
        buses.list_all.return_value = found

        assert service.list_buses() == found

    def test_list_buses_returns_an_empty_list_when_there_are_none(self, service, buses):
        """Check that having no buses is not an error.

        @param service: service under test.
        @type service: BusService
        @param buses: mocked bus repository.
        @type buses: MagicMock
        """
        buses.list_all.return_value = []

        assert service.list_buses() == []

    def test_get_bus_returns_the_bus_found(self, service, buses):
        """Check that the service returns the bus and asks the repository for its id.

        @param service: service under test.
        @type service: BusService
        @param buses: mocked bus repository.
        @type buses: MagicMock
        """
        bus = Bus(id=4, code="Bus AN-104")
        buses.get_by_id.return_value = bus

        assert service.get_bus(4) is bus
        buses.get_by_id.assert_called_once_with(4)

    def test_get_bus_raises_not_found_when_it_does_not_exist(self, service, buses):
        """Check that an unknown id raises NotFoundException with its message.

        @param service: service under test.
        @type service: BusService
        @param buses: mocked bus repository.
        @type buses: MagicMock
        """
        buses.get_by_id.return_value = None

        with pytest.raises(NotFoundException) as error:
            service.get_bus(999)

        assert BusService.BUS_NOT_FOUND_MESSAGE in str(error.value)
