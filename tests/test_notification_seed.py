"""Unit tests for the notification seed with the repository and service mocked."""

from unittest.mock import MagicMock, patch

import pytest

from app.models.notification import Notification, NotificationType
from app.models.user import User
from app.seeds.notifications import SAMPLES, seed_notifications


class TestSeedNotifications:
    """Tests for seed_notifications."""

    def test_sends_every_sample_through_notify(self, faker):
        """Check that the four samples go through notify and the skipped ones are left out.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user = User(id=faker.random_int(min=1), email=faker.email())
        service = MagicMock()
        service.notify.side_effect = lambda user_id, kind, title, message: (
            None if kind is NotificationType.OPERATIONAL else Notification(type=kind.value)
        )

        with patch("app.seeds.notifications.UserRepository") as users, patch(
            "app.seeds.notifications.NotificationService", return_value=service
        ):
            users.return_value.get_by_email.return_value = user
            created = seed_notifications(MagicMock(), f"  {user.email.upper()} ")

        users.return_value.get_by_email.assert_called_once_with(user.email.lower())
        assert service.notify.call_count == len(SAMPLES) == 4
        assert [notification.type for notification in created] == ["service", "favorite", "stop"]

    def test_unknown_email_raises(self, faker):
        """Check that an email without account stops the seed.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        with patch("app.seeds.notifications.UserRepository") as users:
            users.return_value.get_by_email.return_value = None
            with pytest.raises(ValueError):
                seed_notifications(MagicMock(), faker.email())
