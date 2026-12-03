"""Unit tests for AuthService with the user repository mocked."""

from unittest.mock import MagicMock, patch

import bcrypt
import jwt
import pytest
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.constants import MAX_PASSWORD_BYTES
from app.core.security import PasswordHasher
from app.exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.schemas.auth import LoginRequest
from app.schemas.user import UserCreate
from app.services.auth_service import AuthService


@pytest.fixture
def db() -> MagicMock:
    """Mocked database session.

    @return: mock that stands for the SQLAlchemy session.
    @rtype: MagicMock
    """
    return MagicMock()


@pytest.fixture
def users() -> MagicMock:
    """Mocked user repository with no registered users.

    @return: mock that stands for UserRepository.
    @rtype: MagicMock
    """
    repository = MagicMock()
    repository.get_by_email.return_value = None
    repository.create.side_effect = lambda user: user
    return repository


@pytest.fixture
def service(db, users) -> AuthService:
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


class TestAuthServiceRegisterUser:
    """Tests for AuthService.register_user."""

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


class TestAuthServiceLogin:
    """Tests for AuthService.login."""

    @pytest.fixture
    def password(self, faker) -> str:
        """Plain password of the stored user, generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: plain password.
        @rtype: str
        """
        return faker.password(length=10)

    @pytest.fixture
    def stored_user(self, faker, password) -> User:
        """User saved in the mocked repository with a real bcrypt hash.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @param password: plain password of the user.
        @type password: str
        @return: stored user.
        @rtype: User
        """
        return User(
            id=faker.random_int(min=1, max=9999),
            name=faker.name(),
            email=faker.email(),
            password_hash=PasswordHasher.hash(password),
            created_at=faker.date_time(),
        )

    def test_returns_a_token_for_the_user(self, service, users, stored_user, password):
        """Check that valid credentials return a JWT whose subject is the user id.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param stored_user: user saved in the repository.
        @type stored_user: User
        @param password: plain password of the user.
        @type password: str
        """
        users.get_by_email.return_value = stored_user

        session = service.login(LoginRequest(email=stored_user.email, password=password))

        claims = jwt.decode(session.access_token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        assert claims["sub"] == str(stored_user.id)
        assert claims["exp"] - claims["iat"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        assert session.token_type == "bearer"
        assert session.expires_in == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        assert (session.user.id, session.user.email) == (stored_user.id, stored_user.email)

    def test_wrong_password_raises_generic_unauthorized(self, service, users, stored_user, faker):
        """Check that a wrong password raises 401 with the generic message.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param stored_user: user saved in the repository.
        @type stored_user: User
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.get_by_email.return_value = stored_user

        with pytest.raises(UnauthorizedException) as error:
            service.login(LoginRequest(email=stored_user.email, password=faker.password(length=12)))

        assert error.value.message == AuthService.INVALID_CREDENTIALS_MESSAGE

    def test_unknown_email_raises_the_same_generic_unauthorized(self, service, users, faker):
        """Check that an unknown email gets exactly the same 401 as a wrong password.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.get_by_email.return_value = None

        with pytest.raises(UnauthorizedException) as error:
            service.login(LoginRequest(email=faker.email(), password=faker.password()))

        assert error.value.message == AuthService.INVALID_CREDENTIALS_MESSAGE

    def test_unknown_email_still_checks_a_password_hash(self, service, users, faker):
        """Check that bcrypt also runs for an unknown email, so the answer takes the same time.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.get_by_email.return_value = None
        password = faker.password()

        with patch("app.services.auth_service.PasswordHasher.verify", return_value=False) as verify:
            with pytest.raises(UnauthorizedException):
                service.login(LoginRequest(email=faker.email(), password=password))

        verify.assert_called_once_with(password, AuthService.DUMMY_PASSWORD_HASH)

    def test_searches_the_normalized_email(self, service, users, faker):
        """Check that the repository receives the email in lowercase and without spaces.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.get_by_email.return_value = None
        email = faker.email()

        with pytest.raises(UnauthorizedException):
            service.login(LoginRequest(email=f"  {email.upper()} ", password=faker.password()))

        users.get_by_email.assert_called_once_with(email.lower())

    def test_password_longer_than_the_bcrypt_limit_is_rejected(self, service, users, stored_user, password, faker):
        """Check the corner case of the right password followed by enough text to pass 72 bytes.

        @param service: service under test.
        @type service: AuthService
        @param users: mocked user repository.
        @type users: MagicMock
        @param stored_user: user saved in the repository.
        @type stored_user: User
        @param password: plain password of the user.
        @type password: str
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        users.get_by_email.return_value = stored_user
        too_long = password + faker.pystr(min_chars=MAX_PASSWORD_BYTES, max_chars=MAX_PASSWORD_BYTES)

        with pytest.raises(UnauthorizedException) as error:
            service.login(LoginRequest(email=stored_user.email, password=too_long))

        assert error.value.message == AuthService.INVALID_CREDENTIALS_MESSAGE
