"""Unit tests for NotificationService with the repositories mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.core.constants import MAX_NOTIFICATIONS_LISTED, NOTIFICATION_MESSAGE_LENGTH, NOTIFICATION_TITLE_LENGTH
from app.models.notification import Notification, NotificationType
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
def notifications() -> MagicMock:
    """Mocked notification repository that returns what it saves.

    @return: mock that stands for NotificationRepository.
    @rtype: MagicMock
    """
    repository = MagicMock()
    repository.create.side_effect = lambda notification: notification
    return repository


@pytest.fixture
def service(preferences, notifications) -> NotificationService:
    """NotificationService with the mocked repositories.

    @param preferences: mocked preference repository.
    @type preferences: MagicMock
    @param notifications: mocked notification repository.
    @type notifications: MagicMock
    @return: service under test.
    @rtype: NotificationService
    """
    with patch("app.services.notification_service.NotificationPreferenceRepository", return_value=preferences), patch(
        "app.services.notification_service.NotificationRepository", return_value=notifications
    ):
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


class TestNotificationServiceNotify:
    """Tests for NotificationService.notify."""

    @pytest.mark.parametrize("kind", [kind for kind in NotificationType if kind is not NotificationType.SYSTEM])
    def test_kind_turned_off_is_not_created(self, service, preferences, notifications, kind, faker):
        """Check that every kind with its switch off is skipped.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param kind: kind of notification.
        @type kind: NotificationType
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        switches = {field: True for field in PREFERENCE_FIELDS}
        switches[NotificationService.PREFERENCE_BY_TYPE[kind]] = False
        preferences.get.return_value = NotificationPreference(user_id=1, **switches)

        assert service.notify(1, kind, faker.sentence(), faker.text()) is None
        notifications.create.assert_not_called()

    @pytest.mark.parametrize("kind", [kind for kind in NotificationType if kind is not NotificationType.SYSTEM])
    def test_kind_turned_on_is_created(self, service, preferences, notifications, kind, faker):
        """Check that every kind with its switch on is saved unread.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param kind: kind of notification.
        @type kind: NotificationType
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        preferences.get.return_value = NotificationPreference(user_id=1, **{field: True for field in PREFERENCE_FIELDS})
        title, message = faker.sentence(), faker.text()

        created = service.notify(1, kind, title, message)

        notifications.create.assert_called_once_with(created)
        assert (created.user_id, created.type, created.title, created.message, created.read) == (
            1, kind.value, title, message, False
        )

    def test_system_always_arrives(self, service, preferences, notifications, faker):
        """Check that a system notification is created even with every switch off.

        @param service: service under test.
        @type service: NotificationService
        @param preferences: mocked preference repository.
        @type preferences: MagicMock
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        preferences.get.return_value = NotificationPreference(user_id=1, **{field: False for field in PREFERENCE_FIELDS})

        created = service.notify(1, NotificationType.SYSTEM, faker.sentence(), faker.text())

        assert created.type == "system"
        notifications.create.assert_called_once()

    def test_operational_is_skipped_with_the_defaults(self, service, notifications, faker):
        """Check that a user without saved preferences does not get operational notices.

        @param service: service under test.
        @type service: NotificationService
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        assert service.notify(1, NotificationType.OPERATIONAL, faker.sentence(), faker.text()) is None
        assert service.notify(1, NotificationType.BUS, faker.sentence(), faker.text()) is not None
        notifications.create.assert_called_once()

    def test_long_title_and_message_are_cut(self, service, faker):
        """Check the edge case of texts longer than their columns.

        @param service: service under test.
        @type service: NotificationService
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        title = faker.pystr(min_chars=NOTIFICATION_TITLE_LENGTH + 5, max_chars=NOTIFICATION_TITLE_LENGTH + 5)
        message = faker.pystr(min_chars=NOTIFICATION_MESSAGE_LENGTH + 5, max_chars=NOTIFICATION_MESSAGE_LENGTH + 5)

        created = service.notify(1, NotificationType.SYSTEM, title, message)

        assert (len(created.title), len(created.message)) == (NOTIFICATION_TITLE_LENGTH, NOTIFICATION_MESSAGE_LENGTH)


class TestNotificationServiceInbox:
    """Tests for NotificationService.list_notifications and mark_all_read."""

    def test_lists_at_most_30(self, service, notifications, faker):
        """Check that the inbox asks the repository for the 30 newest notifications.

        @param service: service under test.
        @type service: NotificationService
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)
        rows = [Notification(id=1)]
        notifications.list_recent.return_value = rows

        assert service.list_notifications(user_id) == rows
        assert MAX_NOTIFICATIONS_LISTED == 30
        notifications.list_recent.assert_called_once_with(user_id, MAX_NOTIFICATIONS_LISTED)

    def test_mark_all_read_uses_the_user(self, service, notifications, faker):
        """Check that only the notifications of the user are marked.

        @param service: service under test.
        @type service: NotificationService
        @param notifications: mocked notification repository.
        @type notifications: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)

        service.mark_all_read(user_id)

        notifications.mark_all_read.assert_called_once_with(user_id)
