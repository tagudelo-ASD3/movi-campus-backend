"""Unit tests for NotificationRepository with the database session mocked."""

from unittest.mock import MagicMock

import pytest

from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository


class TestNotificationRepository:
    """Tests for NotificationRepository."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def repository(self, db) -> NotificationRepository:
        """Repository that uses the mocked session.

        @param db: mocked database session.
        @type db: MagicMock
        @return: repository under test.
        @rtype: NotificationRepository
        """
        return NotificationRepository(db)

    def test_create_adds_commits_and_refreshes(self, repository, db, faker):
        """Check that create saves the notification and returns it.

        @param repository: repository under test.
        @type repository: NotificationRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        notification = Notification(user_id=faker.random_int(min=1), title=faker.sentence())

        assert repository.create(notification) is notification
        db.add.assert_called_once_with(notification)
        db.commit.assert_called_once()
        db.refresh.assert_called_once_with(notification)

    def test_list_recent_orders_by_date_and_limits(self, repository, db, faker):
        """Check that the query filters by user, orders newest first and applies the limit.

        @param repository: repository under test.
        @type repository: NotificationRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        rows = [Notification(id=2), Notification(id=1)]
        query = db.query.return_value
        query.filter.return_value.order_by.return_value.limit.return_value.all.return_value = rows

        assert repository.list_recent(faker.random_int(min=1), 30) == rows
        db.query.assert_called_once_with(Notification)
        order = [str(clause) for clause in query.filter.return_value.order_by.call_args.args]
        assert order == ["notifications.created_at DESC", "notifications.id DESC"]
        query.filter.return_value.order_by.return_value.limit.assert_called_once_with(30)

    def test_mark_all_read_updates_and_commits(self, repository, db, faker):
        """Check that only unread rows are updated and the change is confirmed.

        @param repository: repository under test.
        @type repository: NotificationRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        update = db.query.return_value.filter.return_value.update
        update.return_value = 4

        assert repository.mark_all_read(faker.random_int(min=1)) == 4
        assert len(db.query.return_value.filter.call_args.args) == 2
        update.assert_called_once_with({Notification.read: True}, synchronize_session=False)
        db.commit.assert_called_once()
