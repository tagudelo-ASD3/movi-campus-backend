"""Revoked token repository: database access for the revoked_tokens table."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.revoked_token import RevokedToken


class RevokedTokenRepository:
    """Read and write the access tokens closed with the logout.

    @ivar db: database session used by every query.
    """

    def __init__(self, db: Session) -> None:
        """Create the repository over a database session.

        @param db: open database session.
        @type db: Session
        """
        self.db = db

    def is_revoked(self, token_id: str) -> bool:
        """Tell whether a token was closed.

        @param token_id: value of the "jti" claim of the token.
        @type token_id: str
        @return: True if the token is in the table.
        @rtype: bool
        """
        return self.db.get(RevokedToken, token_id) is not None

    def revoke(self, token_id: str, expires_at: datetime, now: datetime) -> None:
        """Save a closed token and delete the ones that already expired, in one transaction.

        An expired token is rejected by its own expiration, so keeping its row is useless.

        @param token_id: value of the "jti" claim of the token.
        @type token_id: str
        @param expires_at: expiration of the token in UTC, without time zone.
        @type expires_at: datetime
        @param now: current time in UTC, without time zone.
        @type now: datetime
        """
        self.db.query(RevokedToken).filter(RevokedToken.expires_at < now).delete(synchronize_session=False)
        self.db.merge(RevokedToken(token_id=token_id, expires_at=expires_at))
        self.db.commit()
