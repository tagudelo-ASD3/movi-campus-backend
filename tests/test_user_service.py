"""Unit tests for UserService with the user repository mocked."""

from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.constants import MAX_PHOTO_BYTES
from app.exceptions import BadRequestException, ConflictException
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


PNG_PHOTO = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


class TestUserServicePhoto:
    """Tests for UserService.update_photo and UserService.remove_photo."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def users(self) -> MagicMock:
        """Mocked user repository that returns the user it saves.

        @return: mock that stands for UserRepository.
        @rtype: MagicMock
        """
        repository = MagicMock()
        repository.update.side_effect = lambda user: user
        return repository

    @pytest.fixture
    def photos(self) -> MagicMock:
        """Mocked photo storage.

        @return: mock that stands for PhotoStorage.
        @rtype: MagicMock
        """
        storage = MagicMock()
        storage.save.return_value = "/uploads/photos/new.png"
        return storage

    @pytest.fixture
    def service(self, db, users, photos) -> UserService:
        """UserService with the mocked session, repository and storage.

        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @return: service under test.
        @rtype: UserService
        """
        with patch("app.services.user_service.UserRepository", return_value=users), patch(
            "app.services.user_service.PhotoStorage", return_value=photos
        ):
            return UserService(db)

    @pytest.fixture
    def user(self, faker) -> User:
        """Signed in user that already has a photo.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: user of the session.
        @rtype: User
        """
        return User(id=faker.random_int(min=1), name=faker.name(), photo_url="/uploads/photos/old.jpg")

    def test_saves_the_photo_and_deletes_the_old_one(self, service, users, photos, user):
        """Check that the new photo is saved with its real extension and the old file is deleted.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @param user: signed in user.
        @type user: User
        """
        updated = service.update_photo(user, PNG_PHOTO)

        photos.save.assert_called_once_with(PNG_PHOTO, "png")
        users.update.assert_called_once_with(user)
        photos.delete.assert_called_once_with("/uploads/photos/old.jpg")
        assert updated.photo_url == "/uploads/photos/new.png"

    def test_accepts_a_photo_of_exactly_the_limit(self, service, photos, user):
        """Check the edge case of a photo that weighs exactly MAX_PHOTO_BYTES.

        @param service: service under test.
        @type service: UserService
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @param user: signed in user.
        @type user: User
        """
        data = PNG_PHOTO + b"\x00" * (MAX_PHOTO_BYTES - len(PNG_PHOTO))

        service.update_photo(user, data)

        photos.save.assert_called_once()

    @pytest.mark.parametrize(
        "data, message",
        [
            (PNG_PHOTO + b"\x00" * MAX_PHOTO_BYTES, UserService.PHOTO_SIZE_MESSAGE),
            (b"GIF89a" + b"\x00" * 32, UserService.PHOTO_TYPE_MESSAGE),
            (b"", UserService.PHOTO_TYPE_MESSAGE),
        ],
    )
    def test_rejects_large_or_not_allowed_files(self, service, users, photos, user, data, message):
        """Check that a file over the limit, another format or an empty file is rejected before saving.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @param user: signed in user.
        @type user: User
        @param data: content of the file.
        @type data: bytes
        @param message: expected error message.
        @type message: str
        """
        with pytest.raises(BadRequestException) as error:
            service.update_photo(user, data)

        assert error.value.message == message
        photos.save.assert_not_called()
        users.update.assert_not_called()
        assert user.photo_url == "/uploads/photos/old.jpg"

    def test_size_message_says_2_mb(self):
        """Check the text of the size message."""
        assert UserService.PHOTO_SIZE_MESSAGE == "La foto debe pesar máximo 2 MB"

    def test_database_error_deletes_the_new_file_and_keeps_the_old(self, service, db, users, photos, user):
        """Check that if saving the user fails, the new file is removed and the old one is kept.

        @param service: service under test.
        @type service: UserService
        @param db: mocked database session.
        @type db: MagicMock
        @param users: mocked user repository.
        @type users: MagicMock
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @param user: signed in user.
        @type user: User
        """
        users.update.side_effect = RuntimeError("database down")

        with pytest.raises(RuntimeError):
            service.update_photo(user, PNG_PHOTO)

        db.rollback.assert_called_once()
        photos.delete.assert_called_once_with("/uploads/photos/new.png")

    def test_remove_photo_clears_the_url_and_deletes_the_file(self, service, users, photos, user):
        """Check that removing the photo leaves the profile without photo and deletes its file.

        @param service: service under test.
        @type service: UserService
        @param users: mocked user repository.
        @type users: MagicMock
        @param photos: mocked photo storage.
        @type photos: MagicMock
        @param user: signed in user.
        @type user: User
        """
        updated = service.remove_photo(user)

        assert updated.photo_url is None
        users.update.assert_called_once_with(user)
        photos.delete.assert_called_once_with("/uploads/photos/old.jpg")
