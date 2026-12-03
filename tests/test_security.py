"""Unit tests for the bcrypt password hasher."""

import bcrypt

from app.core.security import PasswordHasher


class TestPasswordHasher:
    """Tests for PasswordHasher.hash."""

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
