"""Unit tests for NotificationPreferenceRepository with the database session mocked."""

from unittest.mock import MagicMock

import pytest

from app.models.notification_preference import NotificationPreference
from app.repositories.notification_preference_repository import NotificationPreferenceRepository


class TestNotificationPreferenceRepository:
    """Tests for NotificationPreferenceRepository."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def repository(self, db) -> NotificationPreferenceRepository:
        """Repository that uses the mocked session.

        @param db: mocked database session.
        @type db: MagicMock
        @return: repository under test.
        @rtype: NotificationPreferenceRepository
        """
        return NotificationPreferenceRepository(db)

    def test_get_uses_the_user_id_as_key(self, repository, db, faker):
        """Check that get looks the row up by the user id.

        @param repository: repository under test.
        @type repository: NotificationPreferenceRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1)
        row = NotificationPreference(user_id=user_id)
        db.get.return_value = row

        assert repository.get(user_id) is row
        db.get.assert_called_once_with(NotificationPreference, user_id)

    def test_save_merges_and_commits(self, repository, db, faker):
        """Check that save inserts or replaces the row in one commit.

        @param repository: repository under test.
        @type repository: NotificationPreferenceRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        row = NotificationPreference(user_id=faker.random_int(min=1))
        db.merge.return_value = row

        assert repository.save(row) is row
        db.merge.assert_called_once_with(row)
        db.commit.assert_called_once()
