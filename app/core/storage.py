"""File storage: saves the profile photos in the uploads folder served by the app."""

from pathlib import Path
from typing import Optional
from uuid import uuid4

from app.core.constants import PHOTO_URL_PREFIX


class PhotoStorage:
    """Save and delete profile photos inside UPLOAD_DIR/photos.

    Each photo gets a random name, so a new photo never overwrites another one
    and the URL of the old photo stops working when it is replaced.

    @ivar folder: folder where the photos are written.
    """

    def __init__(self, upload_dir: str) -> None:
        """Create the storage over the uploads folder.

        @param upload_dir: folder served at UPLOADS_URL_PATH.
        @type upload_dir: str
        """
        self.folder = Path(upload_dir) / "photos"

    def save(self, data: bytes, extension: str) -> str:
        """Write a photo with a random name.

        @param data: content of the image.
        @type data: bytes
        @param extension: file extension without the dot, for example "png".
        @type extension: str
        @return: public URL path of the photo, for example /uploads/photos/<name>.png.
        @rtype: str
        """
        self.folder.mkdir(parents=True, exist_ok=True)
        name = f"{uuid4().hex}.{extension}"
        (self.folder / name).write_bytes(data)
        return f"{PHOTO_URL_PREFIX}{name}"

    def delete(self, url: Optional[str]) -> None:
        """Delete the file of a photo URL made by save; any other value is ignored.

        Only a plain file name inside the photos folder is deleted, so a URL like
        /uploads/photos/../../app/main.py never removes a file outside it.

        @param url: URL path saved in the profile, or None.
        @type url: Optional[str]
        """
        if not url or not url.startswith(PHOTO_URL_PREFIX):
            return
        name = url[len(PHOTO_URL_PREFIX):]
        if not name or name != Path(name).name:
            return
        (self.folder / name).unlink(missing_ok=True)
