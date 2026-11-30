from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.exceptions import UnauthorizedException

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise UnauthorizedException("Debes iniciar sesión")
    payload = decode_access_token(credentials.credentials)
    return payload["sub"]
