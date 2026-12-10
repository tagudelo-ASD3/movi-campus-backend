"""User endpoints: profile and photo of the signed in user."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.constants import MAX_PHOTO_BYTES

from app.models.user import User
from app.routers.dependencies import get_current_session, get_user_service
from app.schemas.user import UserResponse, UserUpdate
from app.services.auth_service import AuthenticatedSession
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Usuarios"])


@router.get("/me", response_model=UserResponse)
def get_profile(session: AuthenticatedSession = Depends(get_current_session)) -> User:
    """Return the profile of the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @return: the signed in user; response_model UserResponse keeps only its public data.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return session.user


@router.put("/me", response_model=UserResponse)
def update_profile(
    data: UserUpdate,
    session: AuthenticatedSession = Depends(get_current_session),
    service: UserService = Depends(get_user_service),
) -> User:
    """Change the name and the email of the signed in user.

    @param data: new name and email.
    @type data: UserUpdate
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: user service of the request.
    @type service: UserService
    @return: the updated user.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise ConflictException: if another account already uses the new email (409).
    """
    return service.update_profile(session.user, data)


@router.post("/me/photo", response_model=UserResponse)
async def upload_photo(
    file: UploadFile = File(description="Imagen JPG, PNG o WEBP de máximo 2 MB"),
    session: AuthenticatedSession = Depends(get_current_session),
    service: UserService = Depends(get_user_service),
) -> User:
    """Replace the profile photo of the signed in user.

    Only MAX_PHOTO_BYTES plus one byte are read, enough to know that a bigger
    file is too large without loading it whole.

    @param file: image sent as multipart/form-data in the "file" field.
    @type file: UploadFile
    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: user service of the request.
    @type service: UserService
    @return: the user with the URL of the new photo.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    @raise BadRequestException: if the file is too large or is not a JPG, PNG or WEBP image (400).
    """
    data = await file.read(MAX_PHOTO_BYTES + 1)
    return service.update_photo(session.user, data)


@router.delete("/me/photo", response_model=UserResponse)
def remove_photo(
    session: AuthenticatedSession = Depends(get_current_session),
    service: UserService = Depends(get_user_service),
) -> User:
    """Delete the profile photo of the signed in user.

    @param session: session of the token sent in the Authorization header.
    @type session: AuthenticatedSession
    @param service: user service of the request.
    @type service: UserService
    @return: the user without photo.
    @rtype: User
    @raise UnauthorizedException: if the token is missing or not valid (401).
    """
    return service.remove_photo(session.user)
