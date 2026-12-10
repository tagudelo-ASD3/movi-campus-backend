"""User service: business rules for the profile and the photo of the signed in user."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import MAX_PHOTO_BYTES
from app.core.storage import PhotoStorage
from app.exceptions import BadRequestException, ConflictException
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserUpdate
from app.services.auth_service import AuthService
from app.utils.images import detect_image_extension


class UserService:
    """Business rules for the profile.

    EMAIL_TAKEN_MESSAGE is the same message of the registration.
    PHOTO_TYPE_MESSAGE and PHOTO_SIZE_MESSAGE are returned when the photo is not
    a JPG, PNG or WEBP image or when it weighs more than MAX_PHOTO_BYTES.

    @ivar db: database session of the request.
    @ivar users: repository used to read and save users.
    @ivar photos: storage where the profile photos are saved.
    """

    EMAIL_TAKEN_MESSAGE = AuthService.EMAIL_TAKEN_MESSAGE
    PHOTO_TYPE_MESSAGE = "La foto debe ser una imagen JPG, PNG o WEBP"
    PHOTO_SIZE_MESSAGE = f"La foto debe pesar máximo {MAX_PHOTO_BYTES // (1024 * 1024)} MB"

    def __init__(self, db: Session) -> None:
        """Create the service over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db
        self.users = UserRepository(db)
        self.photos = PhotoStorage(settings.UPLOAD_DIR)

    def update_profile(self, user: User, data: UserUpdate) -> User:
        """Change the name and the email of the signed in user.

        @param user: signed in user, loaded in the session of the request.
        @type user: User
        @param data: new name and email, already validated and normalized.
        @type data: UserUpdate
        @return: the updated user.
        @rtype: User
        @raise ConflictException: if another account already uses the new email.
        """
        if data.email != user.email:
            other = self.users.get_by_email(data.email)
            if other is not None and other.id != user.id:
                raise ConflictException(self.EMAIL_TAKEN_MESSAGE)

        user.name = data.name
        user.email = data.email
        try:
            return self.users.update(user)
        except IntegrityError as exc:
            self.db.rollback()
            raise ConflictException(self.EMAIL_TAKEN_MESSAGE) from exc

    def update_photo(self, user: User, data: bytes) -> User:
        """Save a new profile photo and delete the previous one.

        The type is read from the content of the file, not from its name.

        @param user: signed in user, loaded in the session of the request.
        @type user: User
        @param data: content of the uploaded file.
        @type data: bytes
        @return: the user with the URL of the new photo.
        @rtype: User
        @raise BadRequestException: if the file weighs more than MAX_PHOTO_BYTES or is
            not a JPG, PNG or WEBP image.
        """
        if len(data) > MAX_PHOTO_BYTES:
            raise BadRequestException(self.PHOTO_SIZE_MESSAGE)
        extension = detect_image_extension(data)
        if extension is None:
            raise BadRequestException(self.PHOTO_TYPE_MESSAGE)

        previous_url = user.photo_url
        new_url = self.photos.save(data, extension)
        user.photo_url = new_url
        try:
            updated = self.users.update(user)
        except Exception:
            self.db.rollback()
            self.photos.delete(new_url)
            raise
        self.photos.delete(previous_url)
        return updated

    def remove_photo(self, user: User) -> User:
        """Delete the profile photo, so the frontend shows the initials again.

        @param user: signed in user, loaded in the session of the request.
        @type user: User
        @return: the user without photo.
        @rtype: User
        """
        previous_url = user.photo_url
        user.photo_url = None
        updated = self.users.update(user)
        self.photos.delete(previous_url)
        return updated
