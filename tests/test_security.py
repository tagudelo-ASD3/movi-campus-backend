"""Unit tests for the password hasher and the JWT token manager."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.constants import MAX_PASSWORD_BYTES, MIN_JWT_SECRET_LENGTH, TOKEN_ID_LENGTH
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


    def test_verify_rejects_the_password_plus_extra_text(self, faker):
        """Check that the stored 72-byte password followed by more text does not match.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        password = faker.pystr(min_chars=MAX_PASSWORD_BYTES, max_chars=MAX_PASSWORD_BYTES)
        hashed = PasswordHasher.hash(password)

        assert PasswordHasher.verify(password, hashed) is True
        assert PasswordHasher.verify(password + faker.pystr(min_chars=1, max_chars=10), hashed) is False

    def test_verify_returns_false_for_an_invalid_hash(self, faker):
        """Check that a stored value that is not a bcrypt hash does not match and does not fail.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        assert PasswordHasher.verify(faker.password(), faker.pystr()) is False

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

    def test_each_token_has_a_different_id(self, faker):
        """Check that two tokens of the same user have different jti, so one can be closed alone.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1, max=99999)

        first, second = (
            TokenManager.decode_access_token(TokenManager.create_access_token(user_id)) for _ in range(2)
        )

        assert len(first["jti"]) == TOKEN_ID_LENGTH
        assert first["jti"] != second["jti"]

    def test_decode_returns_the_claims(self, faker):
        """Check that decode_access_token reads a token made by create_access_token.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        user_id = faker.random_int(min=1, max=99999)

        claims = TokenManager.decode_access_token(TokenManager.create_access_token(user_id))

        assert claims["sub"] == str(user_id)
        assert set(TokenManager.REQUIRED_CLAIMS) <= set(claims)

    def test_decode_rejects_a_token_without_id(self, faker):
        """Check that a token without jti, like the ones made before the logout existed, is rejected.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        now = datetime.now(timezone.utc)
        claims = {"sub": str(faker.random_int(min=1)), "iat": now, "exp": now + timedelta(minutes=5)}
        token = jwt.encode(claims, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

        with pytest.raises(jwt.MissingRequiredClaimError):
            TokenManager.decode_access_token(token)

    def test_decode_rejects_an_unsigned_token(self, faker):
        """Check that a token with the "none" algorithm is rejected.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        now = datetime.now(timezone.utc)
        claims = {"sub": "1", "jti": faker.uuid4(), "iat": now, "exp": now + timedelta(minutes=5)}

        with pytest.raises(jwt.InvalidAlgorithmError):
            TokenManager.decode_access_token(jwt.encode(claims, None, algorithm="none"))


class TestJwtSettings:
    """Tests for the JWT settings checked when the application starts."""

    @pytest.fixture
    def env(self, faker) -> dict:
        """Valid settings values generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: keyword arguments accepted by Settings.
        @rtype: dict
        """
        return {
            "DB_HOST": faker.hostname(),
            "DB_USER": faker.user_name(),
            "DB_PASSWORD": faker.password(),
            "DB_NAME": faker.word(),
            "CORS_ORIGINS": [faker.url()],
            "JWT_SECRET_KEY": faker.pystr(min_chars=MIN_JWT_SECRET_LENGTH, max_chars=64),
        }

    def test_accepts_a_secret_of_the_minimum_length(self, env, faker):
        """Check the edge case of a secret with exactly MIN_JWT_SECRET_LENGTH characters.

        @param env: valid settings values.
        @type env: dict
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        secret = faker.pystr(min_chars=MIN_JWT_SECRET_LENGTH, max_chars=MIN_JWT_SECRET_LENGTH)

        assert Settings(**{**env, "JWT_SECRET_KEY": secret}).JWT_SECRET_KEY == secret

    @pytest.mark.parametrize(
        "field, value",
        [
            ("JWT_SECRET_KEY", ""),
            ("JWT_SECRET_KEY", "x" * (MIN_JWT_SECRET_LENGTH - 1)),
            ("ACCESS_TOKEN_EXPIRE_MINUTES", 0),
            ("ACCESS_TOKEN_EXPIRE_MINUTES", -5),
            ("JWT_ALGORITHM", "none"),
            ("JWT_ALGORITHM", "RS256"),
        ],
    )
    def test_rejects_unsafe_values(self, env, field, value):
        """Check that the application does not start with an unsafe JWT setting.

        @param env: valid settings values.
        @type env: dict
        @param field: setting that gets the unsafe value.
        @type field: str
        @param value: unsafe value.
        @type value: object
        """
        with pytest.raises(ValidationError):
            Settings(**{**env, field: value})

class TestDatabaseUrl:
    """Tests for Settings.database_url."""

    @pytest.fixture
    def env(self, faker) -> dict:
        """Valid settings values generated with Faker.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: keyword arguments accepted by Settings.
        @rtype: dict
        """
        return {
            "DB_HOST": faker.hostname(),
            "DB_USER": faker.user_name(),
            "DB_PASSWORD": faker.pystr(),
            "DB_NAME": faker.word(),
            "CORS_ORIGINS": [faker.url()],
            "JWT_SECRET_KEY": faker.pystr(min_chars=MIN_JWT_SECRET_LENGTH, max_chars=64),
        }

    def test_url_without_ssl_ca(self, env):
        """Check that the URL has no TLS option when DB_SSL_CA is not set.

        @param env: valid settings values.
        @type env: dict
        """
        url = Settings(**env).database_url

        assert url.endswith(f"@{env['DB_HOST']}:3306/{env['DB_NAME']}?charset=utf8mb4")
        assert "ssl_ca" not in url

    def test_url_with_ssl_ca(self, env, faker):
        """Check that DB_SSL_CA adds the CA file path to the URL.

        @param env: valid settings values.
        @type env: dict
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        ca_path = faker.file_path(extension="pem")

        url = Settings(**{**env, "DB_SSL_CA": ca_path}).database_url

        assert url.endswith(f"?charset=utf8mb4&ssl_ca={ca_path}")
