"""Unit tests for UserRepository with the database session mocked."""

from unittest.mock import MagicMock

import pytest

from app.models.user import User
from app.repositories.user_repository import UserRepository


class TestUserRepository:
    """Tests for UserRepository."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def repository(self, db) -> UserRepository:
        """Repository that uses the mocked session.

        @param db: mocked database session.
        @type db: MagicMock
        @return: repository under test.
        @rtype: UserRepository
        """
        return UserRepository(db)

    def test_get_by_email_returns_the_query_result(self, repository, db, faker):
        """Check that get_by_email returns what the query finds.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user = User(email=faker.email())
        db.query.return_value.filter.return_value.one_or_none.return_value = user

        assert repository.get_by_email(user.email) is user
        db.query.assert_called_once_with(User)

    def test_get_by_email_returns_none_when_not_found(self, repository, db, faker):
        """Check that get_by_email returns None when there is no user.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        db.query.return_value.filter.return_value.one_or_none.return_value = None

        assert repository.get_by_email(faker.email()) is None

    def test_create_adds_commits_and_refreshes(self, repository, db, faker):
        """Check that create saves the user and returns it.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user = User(name=faker.name(), email=faker.email(), password_hash=faker.sha256())

        assert repository.create(user) is user
        db.add.assert_called_once_with(user)
        db.commit.assert_called_once()
        db.refresh.assert_called_once_with(user)

    def test_get_by_id_uses_the_primary_key(self, repository, db, faker):
        """Check that get_by_id looks the user up by its primary key.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user = User(id=faker.random_int(min=1))
        db.get.return_value = user

        assert repository.get_by_id(user.id) is user
        db.get.assert_called_once_with(User, user.id)

    def test_get_by_id_returns_none_when_not_found(self, repository, db, faker):
        """Check that get_by_id returns None when there is no user.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        db.get.return_value = None

        assert repository.get_by_id(faker.random_int(min=1)) is None

    def test_update_commits_and_refreshes(self, repository, db, faker):
        """Check that update confirms the changes and reloads the user.

        @param repository: repository under test.
        @type repository: UserRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user = User(id=faker.random_int(min=1), name=faker.name(), email=faker.email())

        assert repository.update(user) is user
        db.commit.assert_called_once()
        db.refresh.assert_called_once_with(user)
        db.add.assert_not_called()
