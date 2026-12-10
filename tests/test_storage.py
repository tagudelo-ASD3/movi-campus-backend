"""Unit tests for PhotoStorage over a temporary folder."""

import pytest

from app.core.constants import PHOTO_URL_PREFIX
from app.core.storage import PhotoStorage


class TestPhotoStorage:
    """Tests for PhotoStorage."""

    @pytest.fixture
    def storage(self, tmp_path) -> PhotoStorage:
        """Storage over an empty temporary folder.

        @param tmp_path: temporary folder provided by pytest.
        @type tmp_path: pathlib.Path
        @return: storage under test.
        @rtype: PhotoStorage
        """
        return PhotoStorage(str(tmp_path))

    def test_save_writes_the_file_and_returns_its_url(self, storage, faker):
        """Check that the photo is written under photos/ with a random name.

        @param storage: storage under test.
        @type storage: PhotoStorage
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        data = faker.binary(length=64)

        url = storage.save(data, "png")

        assert url.startswith(PHOTO_URL_PREFIX) and url.endswith(".png")
        assert (storage.folder / url[len(PHOTO_URL_PREFIX):]).read_bytes() == data

    def test_two_photos_get_different_names(self, storage, faker):
        """Check that saving twice never overwrites a photo.

        @param storage: storage under test.
        @type storage: PhotoStorage
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        assert storage.save(faker.binary(length=8), "jpg") != storage.save(faker.binary(length=8), "jpg")

    def test_delete_removes_the_file(self, storage, faker):
        """Check that delete removes a saved photo.

        @param storage: storage under test.
        @type storage: PhotoStorage
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        url = storage.save(faker.binary(length=8), "webp")

        storage.delete(url)

        assert list(storage.folder.iterdir()) == []

    @pytest.mark.parametrize("url", [None, "", PHOTO_URL_PREFIX, "/uploads/photos/no-existe.png", "https://example.com/a.png"])
    def test_delete_ignores_missing_or_foreign_urls(self, storage, url):
        """Check that delete does not fail for empty, unknown or external URLs.

        @param storage: storage under test.
        @type storage: PhotoStorage
        @param url: URL that does not point to a saved photo.
        @type url: str
        """
        storage.delete(url)

    def test_delete_never_leaves_the_photos_folder(self, storage, tmp_path, faker):
        """Check that a URL with ../ does not delete a file outside the photos folder.

        @param storage: storage under test.
        @type storage: PhotoStorage
        @param tmp_path: temporary folder provided by pytest.
        @type tmp_path: pathlib.Path
        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        outside = tmp_path / "keep.txt"
        outside.write_text(faker.text())

        storage.delete(f"{PHOTO_URL_PREFIX}../keep.txt")

        assert outside.exists()
