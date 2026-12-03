"""Unit tests for AuthService with the user repository mocked."""

from unittest.mock import MagicMock, patch

import bcrypt
import pytest
from sqlalchemy.exc import IntegrityError

from app.exceptions import ConflictException
from app.models.user import User
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService


class TestAuthServiceRegisterUser:
    """Tests for AuthService.register_user."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def users(self) -> MagicMock:
        """Mocked user repository with no registered users.

        @return: mock that stands for UserRepository.
        @rtype: MagicMock
        """
        repository = MagicMock()
        repository.get_by_email.return_value = None
        repository.create.side_effect = lambda user: user
        return repository

    @pytest.fixture
    def service(self, db, users) -> AuthService:
        """AuthService that uses the mocked session and repository.

        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @return: service under test.
        @rtype: AuthService
        """
        with patch("app.services.auth_service.UserRepository", return_value=users):
            return AuthService(db)

    @pytest.fixture
    def data(self, faker) -> UserCreate:
        """Valid registration data generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: registration data.
        @rtype: UserCreate
        """
        return UserCreate(name=faker.name(), email=faker.email(), password=faker.password(length=10))

    def test_creates_the_user_with_a_bcrypt_hash(self, service, users, data):
        """Check that the user is saved with a bcrypt hash and not the plain password.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param data: registration data.
        @type data: UserCreate
        """
        user = service.register_user(data)

        users.create.assert_called_once()
        assert isinstance(user, User)
        assert (user.name, user.email) == (data.name, data.email)
        assert user.password_hash != data.password
        assert bcrypt.checkpw(data.password.encode("utf-8"), user.password_hash.encode("utf-8"))

    def test_searches_the_email_before_creating(self, service, users, data):
        """Check that the service looks for the normalized email.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param data: registration data.
        @type data: UserCreate
        """
        service.register_user(data)

        users.get_by_email.assert_called_once_with(data.email)

    def test_raises_conflict_when_the_email_exists(self, service, users, data):
        """Check that an existing email raises ConflictException and nothing is created.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param data: registration data.
        @type data: UserCreate
        """
        users.get_by_email.return_value = User(email=data.email)

        with pytest.raises(ConflictException) as error:
            service.register_user(data)

        assert error.value.message == AuthService.EMAIL_TAKEN_MESSAGE
        users.create.assert_not_called()

    def test_raises_conflict_and_rolls_back_on_integrity_error(self, service, db, users, data):
        """Check the race case: the database rejects the email after the first check.

        @param service: service under test.
        @type service: AuthService
        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @param data: registration data.
        @type data: UserCreate
        """
        users.create.side_effect = IntegrityError("INSERT", {}, Exception("duplicate"))

        with pytest.raises(ConflictException):
            service.register_user(data)

        db.rollback.assert_called_once()
