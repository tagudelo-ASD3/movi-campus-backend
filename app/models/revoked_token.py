"""Revoked token model: access tokens closed with the logout before they expire."""

from sqlalchemy import Column, DateTime, String

from app.core.constants import TOKEN_ID_LENGTH
from app.core.database import Base


class RevokedToken(Base):
    """An access token that is no longer accepted.

    @ivar token_id: value of the "jti" claim of the token.
    @ivar expires_at: expiration of the token in UTC; after it the row can be deleted.
    """

    __tablename__ = "revoked_tokens"

    token_id = Column(String(TOKEN_ID_LENGTH), primary_key=True)
    expires_at = Column(DateTime, nullable=False, index=True)
