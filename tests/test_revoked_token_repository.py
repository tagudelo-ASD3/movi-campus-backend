"""Unit tests for RevokedTokenRepository with the database session mocked."""

from unittest.mock import MagicMock

import pytest

from app.models.revoked_token import RevokedToken
from app.repositories.revoked_token_repository import RevokedTokenRepository


class TestRevokedTokenRepository:
    """Tests for RevokedTokenRepository."""

    @pytest.fixture
    def db(self) -> MagicMock:
        """Mocked database session.

        @return: mock that stands for the SQLAlchemy session.
        @rtype: MagicMock
        """
        return MagicMock()

    @pytest.fixture
    def repository(self, db) -> RevokedTokenRepository:
        """Repository that uses the mocked session.

        @param db: mocked database session.
        @type db: MagicMock
        @return: repository under test.
        @rtype: RevokedTokenRepository
        """
        return RevokedTokenRepository(db)

    def test_is_revoked_when_the_row_exists(self, repository, db, faker):
        """Check that a saved token is reported as closed.

        @param repository: repository under test.
        @type repository: RevokedTokenRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        token_id = faker.uuid4()
        db.get.return_value = RevokedToken(token_id=token_id)

        assert repository.is_revoked(token_id) is True
        db.get.assert_called_once_with(RevokedToken, token_id)

    def test_is_not_revoked_when_the_row_is_missing(self, repository, db, faker):
        """Check that an unknown token is not reported as closed.

        @param repository: repository under test.
        @type repository: RevokedTokenRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        db.get.return_value = None

        assert repository.is_revoked(faker.uuid4()) is False

    def test_revoke_saves_the_token_and_deletes_the_expired_ones(self, repository, db, faker):
        """Check that revoke deletes the expired rows, saves the token and commits once.

        @param repository: repository under test.
        @type repository: RevokedTokenRepository
        @param db: mocked database session.
        @type db: MagicMock
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        token_id, expires_at, now = faker.uuid4(), faker.future_datetime(), faker.date_time()

        repository.revoke(token_id, expires_at, now)

        db.query.assert_called_once_with(RevokedToken)
        db.query.return_value.filter.return_value.delete.assert_called_once_with(synchronize_session=False)
        saved = db.merge.call_args.args[0]
        assert (saved.token_id, saved.expires_at) == (token_id, expires_at)
        db.commit.assert_called_once()
