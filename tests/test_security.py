"""Unit tests for the password hasher and the JWT token manager."""

import bcrypt
import jwt
import pytest

from app.core.config import settings
from app.core.security import PasswordHasher, TokenManager


class TestPasswordHasher:
    """Tests for PasswordHasher.hash and PasswordHasher.verify."""

    def test_hash_is_valid_bcrypt_and_not_plain(self, faker):
        """Check that the hash is not the password and bcrypt can verify it.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        password = faker.password(length=12)

        hashed = PasswordHasher.hash(password)

        assert hashed != password
        assert bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

    def test_same_password_gives_different_hashes(self, faker):
        """Check that a random salt is used for each hash.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        password = faker.password(length=12)

        assert PasswordHasher.hash(password) != PasswordHasher.hash(password)

    def test_verify_accepts_the_right_password(self, faker):
        """Check that verify returns True for the password that was hashed.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        password = faker.password(length=12)

        assert PasswordHasher.verify(password, PasswordHasher.hash(password)) is True

    def test_verify_rejects_another_password(self, faker):
        """Check that verify returns False for a different password.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        hashed = PasswordHasher.hash(faker.password(length=12))

        assert PasswordHasher.verify(faker.password(length=13), hashed) is False


class TestTokenManager:
    """Tests for TokenManager.create_access_token."""

    def test_token_has_the_user_id_and_expiration(self, faker):
        """Check that the token is signed with the secret and has sub, iat and exp.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1, max=99999)

        token = TokenManager.create_access_token(user_id)

        claims = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        assert claims["sub"] == str(user_id)
        assert claims["exp"] - claims["iat"] == settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60

    def test_token_signed_with_another_secret_is_rejected(self, faker):
        """Check that the token cannot be verified with a different secret.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        token = TokenManager.create_access_token(faker.random_int(min=1, max=99999))

        with pytest.raises(jwt.InvalidSignatureError):
            jwt.decode(token, faker.sha256(), algorithms=[settings.JWT_ALGORITHM])

    def test_expired_token_is_rejected(self, faker, monkeypatch):
        """Check the edge case of a token that already expired.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @param monkeypatch: pytest helper to change the settings during the test.
        @type monkeypatch: pytest.MonkeyPatch
        """
        monkeypatch.setattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", -1)
        token = TokenManager.create_access_token(faker.random_int(min=1, max=99999))

        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
