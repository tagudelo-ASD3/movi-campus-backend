"""Unit tests for NotificationService with the repositories mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.models.notification_preference import NotificationPreference
from app.schemas.notification import NotificationPreferences
from app.services.notification_service import NotificationService

PREFERENCE_FIELDS = ("bus", "service_changes", "favorites", "stops", "operational")


@pytest.fixture
def preferences() -> MagicMock:
    """Mocked preference repository of a user that never saved preferences.

    @return: mock that stands for NotificationPreferenceRepository.
    @rtype: MagicMock
    """
    repository = MagicMock()
    repository.get.return_value = None
    repository.save.side_effect = lambda row: row
    return repository


@pytest.fixture
def service(preferences) -> NotificationService:
    """NotificationService with the mocked repositories.

    @param preferences: mocked preference repository.
    @type preferences: MagicMock
    @return: service under test.
    @rtype: NotificationService
    """
    with patch("app.services.notification_service.NotificationPreferenceRepository", return_value=preferences):
        return NotificationService(MagicMock())


def random_preferences(faker) -> NotificationPreferences:
    """Build preferences with random switches.

    @param faker: Faker instance provided by its pytest plugin.
    @type faker: Faker
    @return: random preferences.
    @rtype: NotificationPreferences
    """
    return NotificationPreferences(**{field: faker.pybool() for field in PREFERENCE_FIELDS})


class TestNotificationServicePreferences:
    """Tests for NotificationService.get_preferences and update_preferences."""

    def test_defaults_are_all_on_except_operational(self, service, preferences, faker):
        """Check the defaults of a user that never saved preferences.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)

        result = service.get_preferences(user_id)

        preferences.get.assert_called_once_with(user_id)
        assert result.model_dump() == {
            "bus": True,
            "service_changes": True,
            "favorites": True,
            "stops": True,
            "operational": False,
        }

    def test_defaults_are_a_copy(self, service, faker):
        """Check that changing the returned defaults does not change them for other users.

        @param service: service under test.
        @type service: NotificationService
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        service.get_preferences(faker.random_int(min=1)).bus = False

        assert NotificationService.DEFAULT_PREFERENCES.bus is True

    def test_returns_the_saved_preferences(self, service, preferences, faker):
        """Check that saved preferences win over the defaults.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        saved = random_preferences(faker)
        preferences.get.return_value = NotificationPreference(user_id=1, **saved.model_dump())

        assert service.get_preferences(1) == saved

    def test_update_saves_the_row_of_the_user(self, service, preferences, faker):
        """Check that the five switches are saved with the user id.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id, data = faker.random_int(min=1), random_preferences(faker)

        result = service.update_preferences(user_id, data)

        row = preferences.save.call_args.args[0]
        assert row.user_id == user_id
        assert {field: getattr(row, field) for field in PREFERENCE_FIELDS} == data.model_dump()
        assert result == data
