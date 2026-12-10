"""Unit tests for the image helpers."""

import pytest

from app.utils.images import detect_image_extension

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 8


class TestDetectImageExtension:
    """Tests for detect_image_extension."""

    @pytest.mark.parametrize("data, expected", [(PNG, "png"), (JPEG, "jpg"), (WEBP, "webp")])
    def test_recognizes_the_allowed_images(self, data, expected):
        """Check the three accepted formats.

        @param data: bytes of the image.
        @type data: bytes
        @param expected: expected extension.
        @type expected: str
        """
        assert detect_image_extension(data) == expected

    @pytest.mark.parametrize(
        "data",
        [
            b"",
            b"GIF89a" + b"\x00" * 16,
            b"%PDF-1.7" + b"\x00" * 16,
            b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
            b"RIFF\x24\x00\x00\x00WAVEfmt ",
            b"\x89PN",
        ],
    )
    def test_rejects_other_content(self, data):
        """Check that GIF, PDF, SVG, other RIFF files, cut signatures and empty files are not accepted.

        @param data: bytes that are not an accepted image.
        @type data: bytes
        """
        assert detect_image_extension(data) is None

    def test_does_not_trust_the_text_of_a_random_file(self, faker):
        """Check that random text is not accepted.

        @param faker: Faker instance provided by its pytest plugin.
        @type faker: Faker
        """
        assert detect_image_extension(faker.text().encode("utf-8")) is None
