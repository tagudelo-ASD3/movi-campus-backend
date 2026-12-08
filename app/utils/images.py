"""Image helpers: pure functions to recognize an image by its first bytes."""

from typing import Optional

JPEG_SIGNATURE = b"\xff\xd8\xff"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
WEBP_RIFF = b"RIFF"
WEBP_FORMAT = b"WEBP"


def detect_image_extension(data: bytes) -> Optional[str]:
    """Recognize a JPEG, PNG or WEBP image by its signature, without trusting the file name or type.

    @param data: content of the file.
    @type data: bytes
    @return: "jpg", "png" or "webp", or None if the content is not one of those images.
    @rtype: Optional[str]
    """
    if data.startswith(JPEG_SIGNATURE):
        return "jpg"
    if data.startswith(PNG_SIGNATURE):
        return "png"
    if data[:4] == WEBP_RIFF and data[8:12] == WEBP_FORMAT:
        return "webp"
    return None
