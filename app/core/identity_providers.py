"""Identity providers: check the ID tokens that Google and Apple give to the frontend."""

from dataclasses import dataclass
from typing import Any, Optional, Sequence

import jwt

from app.core.config import settings
from app.core.constants import (
    APPLE_ISSUERS,
    APPLE_JWKS_URL,
    GOOGLE_ISSUERS,
    GOOGLE_JWKS_URL,
)
from app.exceptions import UnauthorizedException


@dataclass(frozen=True)
class ProviderAccount:
    """Account data read from a verified ID token.

    @ivar email: email of the account in lowercase and without spaces.
    @ivar name: full name of the account, or None when the token does not have it.
    """

    email: str
    name: Optional[str]


class IdentityProvider:
    """External provider whose ID tokens are signed with RSA keys published as a JWKS.

    The token is accepted only if its signature matches one of the published
    keys, it was issued for MoviCampus (audience), it comes from one of the
    provider issuers, it has not expired and its email is verified.

    @ivar name: provider name shown in the error message.
    @ivar client_id: MoviCampus client id registered in the provider; it must be the token audience.
    @ivar issuers: accepted values of the "iss" claim.
    @ivar keys: client that downloads and caches the public keys of the provider.
    """

    ALGORITHMS = ["RS256"]
    REQUIRED_CLAIMS = ["iss", "aud", "sub", "exp", "iat", "email"]

    def __init__(self, name: str, jwks_url: str, issuers: Sequence[str], client_id: str) -> None:
        """Create the provider.

        @param name: provider name shown in the error message.
        @type name: str
        @param jwks_url: URL where the provider publishes its public keys.
        @type jwks_url: str
        @param issuers: accepted values of the "iss" claim.
        @type issuers: Sequence[str]
        @param client_id: MoviCampus client id registered in the provider.
        @type client_id: str
        """
        self.name = name
        self.client_id = client_id
        self.issuers = tuple(issuers)
        self.keys = jwt.PyJWKClient(jwks_url)

    @property
    def error_message(self) -> str:
        """Message returned when the token of this provider is not accepted.

        @return: message in Spanish with the provider name.
        @rtype: str
        """
        return f"No se pudo verificar la cuenta de {self.name}"

    def verify(self, id_token: str) -> ProviderAccount:
        """Check an ID token and read the account data.

        @param id_token: ID token that the provider gave to the frontend.
        @type id_token: str
        @return: email and name of the account.
        @rtype: ProviderAccount
        @raise UnauthorizedException: if the token is not valid for MoviCampus or its
            email is not verified.
        """
        try:
            signing_key = self.keys.get_signing_key_from_jwt(id_token)
            claims = jwt.decode(
                id_token,
                signing_key.key,
                algorithms=self.ALGORITHMS,
                audience=self.client_id,
                options={"require": self.REQUIRED_CLAIMS},
            )
        except jwt.PyJWTError as exc:
            raise UnauthorizedException(self.error_message) from exc

        email = str(claims["email"]).strip().lower()
        if claims["iss"] not in self.issuers or not email or not _is_true(claims.get("email_verified")):
            raise UnauthorizedException(self.error_message)
        return ProviderAccount(email=email, name=(claims.get("name") or "").strip() or None)


def _is_true(value: Any) -> bool:
    """Read a boolean claim that may come as a JSON boolean or as the text "true".

    Apple sends email_verified as text and Google as a boolean.

    @param value: value of the claim.
    @type value: Any
    @return: True only for True or the text "true".
    @rtype: bool
    """
    return value is True or (isinstance(value, str) and value.lower() == "true")


google = IdentityProvider("Google", GOOGLE_JWKS_URL, GOOGLE_ISSUERS, settings.GOOGLE_CLIENT_ID)
apple = IdentityProvider("Apple", APPLE_JWKS_URL, APPLE_ISSUERS, settings.APPLE_CLIENT_ID)
