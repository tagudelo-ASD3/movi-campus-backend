"""Unit tests for UserService with the user repository mocked."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.exceptions import ConflictException
from app.models.user import User
from app.schemas.user import UserUpdate
from app.services.user_service import UserService


class TestUserServiceUpdateProfile:
    """Tests for UserService.update_profile."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def users(self) -> MagicMock:
        """Mocked user repository where no other account has the email.

        @return: mock that stands for UserRepository.
        @rtype: MagicMock
        """
        repository = MagicMock()
        repository.get_by_email.return_value = None
        repository.update.side_effect = lambda user: user
        return repository

    @pytest.fixture
    def service(self, db, users) -> UserService:
        """UserService that uses the mocked session and repository.

        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @return: service under test.
        @rtype: UserService
        """
        with patch("app.services.user_service.UserRepository", return_value=users):
            return UserService(db)

    @pytest.fixture
    def user(self, faker) -> User:
        """Signed in user.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: user of the session.
        @rtype: User
        """
        return User(id=faker.random_int(min=1, max=9999), name=faker.name(), email=faker.email())

    def test_changes_name_and_email(self, service, users, user, faker):
        """Check that the new name and email are saved.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        data = UserUpdate(name=faker.name(), email=faker.email())

        updated = service.update_profile(user, data)

        users.get_by_email.assert_called_once_with(data.email)
        users.update.assert_called_once_with(user)
        assert (updated.name, updated.email) == (data.name, data.email)

    def test_same_email_does_not_search_other_accounts(self, service, users, user, faker):
        """Check that changing only the name does not look for the email.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        name = faker.name()

        updated = service.update_profile(user, UserUpdate(name=name, email=user.email))

        users.get_by_email.assert_not_called()
        assert updated.name == name

    def test_email_of_another_account_raises_conflict(self, service, users, user, faker):
        """Check that the email of another account is rejected and nothing changes.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        original = (user.name, user.email)
        other_email = faker.email()
        users.get_by_email.return_value = User(id=user.id + 1, email=other_email)

        with pytest.raises(ConflictException) as error:
            service.update_profile(user, UserUpdate(name=faker.name(), email=other_email))

        assert error.value.message == UserService.EMAIL_TAKEN_MESSAGE == "El correo ya está registrado"
        assert (user.name, user.email) == original
        users.update.assert_not_called()

    def test_integrity_error_raises_conflict_and_rolls_back(self, service, db, users, user, faker):
        """Check the race case: another account takes the email after the first check.

        @param service: service under test.
        @type service: UserService
        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @param user: signed in user.
        @type user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.update.side_effect = IntegrityError("UPDATE", {}, Exception("duplicate"))

        with pytest.raises(ConflictException):
            service.update_profile(user, UserUpdate(name=faker.name(), email=faker.email()))

        db.rollback.assert_called_once()
