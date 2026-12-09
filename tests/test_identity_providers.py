"""Unit tests for IdentityProvider with ID tokens signed by a test RSA key."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from app.core.identity_providers import IdentityProvider, ProviderAccount, apple, google
from app.exceptions import UnauthorizedException

ISSUER = "https://accounts.example.com"


def _rsa_key() -> rsa.RSAPrivateKey:
    """Generate an RSA private key for the tests.

    @return: new 2048-bit key.
    @rtype: rsa.RSAPrivateKey
    """
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class TestIdentityProviderVerify:
    """Tests for IdentityProvider.verify."""

    @pytest.fixture(scope="class")
    def private_key(self) -> rsa.RSAPrivateKey:
        """RSA key that stands for the provider key.

        @return: private key that signs the test tokens.
        @rtype: rsa.RSAPrivateKey
        """
        return _rsa_key()

    @pytest.fixture
    def provider(self, private_key, faker) -> IdentityProvider:
        """Provider whose key client returns the public part of the test key.

        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: provider under test.
        @rtype: IdentityProvider
        """
        provider = IdentityProvider("Proveedor", faker.url(), [ISSUER], faker.uuid4())
        provider.keys = MagicMock()
        provider.keys.get_signing_key_from_jwt.return_value = SimpleNamespace(key=private_key.public_key())
        return provider

    @pytest.fixture
    def claims(self, provider, faker) -> dict:
        """Valid claims of an ID token for the provider.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        @return: claims ready to be signed.
        @rtype: dict
        """
        now = datetime.now(timezone.utc)
        return {
            "iss": ISSUER,
            "aud": provider.client_id,
            "sub": faker.uuid4(),
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "email": faker.email(),
            "email_verified": True,
            "name": faker.name(),
        }

    @staticmethod
    def sign(claims: dict, key: rsa.RSAPrivateKey) -> str:
        """Sign claims with RS256.

        @param claims: claims of the token.
        @type claims: dict
        @param key: RSA key that signs.
        @type key: rsa.RSAPrivateKey
        @return: encoded token.
        @rtype: str
        """
        return jwt.encode(claims, key, algorithm="RS256")

    def test_returns_the_email_and_name(self, provider, claims, private_key):
        """Check that a valid token gives the normalized email and the name.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        """
        token = self.sign({**claims, "email": f" {claims['email'].upper()} "}, private_key)

        assert provider.verify(token) == ProviderAccount(email=claims["email"].lower(), name=claims["name"])

    def test_token_without_name_gives_none(self, provider, claims, private_key):
        """Check the Apple case: the token has no name.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        """
        del claims["name"]

        assert provider.verify(self.sign(claims, private_key)).name is None

    def test_accepts_email_verified_as_text(self, provider, claims, private_key):
        """Check the Apple case: email_verified comes as the text "true".

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        """
        token = self.sign({**claims, "email_verified": "true"}, private_key)

        assert provider.verify(token).email == claims["email"].lower()

    @pytest.mark.parametrize(
        "change",
        [
            {"aud": "another-client-id"},
            {"iss": "https://evil.example.com"},
            {"exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
            {"email_verified": False},
            {"email_verified": "false"},
            {"email_verified": None},
            {"email": "   "},
        ],
    )
    def test_rejects_invalid_claims(self, provider, claims, private_key, change):
        """Check that a token for another app, issuer, expired or with an unverified email is rejected.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        @param change: claims that make the token invalid.
        @type change: dict
        """
        with pytest.raises(UnauthorizedException) as error:
            provider.verify(self.sign({**claims, **change}, private_key))

        assert error.value.message == "No se pudo verificar la cuenta de Proveedor"

    @pytest.mark.parametrize("missing", ["email", "sub", "exp", "aud"])
    def test_rejects_missing_claims(self, provider, claims, private_key, missing):
        """Check that a token without a required claim is rejected.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param private_key: RSA key that signs the test tokens.
        @type private_key: rsa.RSAPrivateKey
        @param missing: claim removed from the token.
        @type missing: str
        """
        del claims[missing]

        with pytest.raises(UnauthorizedException):
            provider.verify(self.sign(claims, private_key))

    def test_rejects_a_token_signed_with_another_key(self, provider, claims):
        """Check that a forged token signed with a key that is not the provider key is rejected.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        """
        with pytest.raises(UnauthorizedException):
            provider.verify(self.sign(claims, _rsa_key()))

    def test_rejects_a_token_signed_with_hmac(self, provider, claims, faker):
        """Check that a token signed with a shared secret instead of RSA is rejected.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param claims: valid claims.
        @type claims: dict
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        with pytest.raises(UnauthorizedException):
            provider.verify(jwt.encode(claims, faker.sha256(), algorithm="HS256"))

    def test_rejects_a_token_whose_key_is_not_found(self, provider, faker):
        """Check that an error of the key client, like an unknown kid or text that is not a JWT, gives 401.

        @param provider: provider under test.
        @type provider: IdentityProvider
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        provider.keys.get_signing_key_from_jwt.side_effect = jwt.PyJWKClientError("not found")

        with pytest.raises(UnauthorizedException):
            provider.verify(faker.pystr())


class TestConfiguredProviders:
    """Tests for the Google and Apple providers built from the settings."""

    def test_google_uses_its_client_id_and_issuers(self):
        """Check the Google provider configuration."""
        assert google.client_id == "test-google-client-id.apps.googleusercontent.com"
        assert set(google.issuers) == {"accounts.google.com", "https://accounts.google.com"}
        assert google.error_message == "No se pudo verificar la cuenta de Google"

    def test_apple_uses_its_client_id_and_issuer(self):
        """Check the Apple provider configuration."""
        assert apple.client_id == "co.edu.movicampus.test"
        assert apple.issuers == ("https://appleid.apple.com",)
        assert apple.error_message == "No se pudo verificar la cuenta de Apple"
