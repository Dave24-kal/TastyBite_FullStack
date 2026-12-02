"""Storage for uploaded food photos.

Files live in backend/uploads/foods/ and are served at /uploads/foods/<name>.
The database stores the *relative* path (/uploads/foods/<name>) so the same
value works whatever address a client uses to reach the API (localhost on a
laptop, 10.0.2.2 on the Android emulator, a LAN IP on a phone).
"""

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status


UPLOAD_ROOT = Path(__file__).resolve().parents[2] / "uploads"
FOOD_IMAGE_DIR = UPLOAD_ROOT / "foods"
FOOD_IMAGE_URL_PREFIX = "/uploads/foods/"

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
_CHUNK_SIZE = 64 * 1024


def _detect_image_extension(header: bytes) -> str | None:
    """Identify the format from the file's first bytes (not its name or the
    client-supplied content type, which can't be trusted)."""
    if header.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return ".webp"
    return None


async def save_food_image(upload: UploadFile) -> str:
    """Validate and store an uploaded photo. Returns its relative URL."""
    data = bytearray()

    while chunk := await upload.read(_CHUNK_SIZE):
        data.extend(chunk)
        if len(data) > MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail="Image is too large. The maximum size is 5 MB.",
            )

    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )

    extension = _detect_image_extension(bytes(data[:16]))
    if extension is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Please upload a JPEG, PNG or WebP image.",
        )

    FOOD_IMAGE_DIR.mkdir(parents=True, exist_ok=True)

    # Server-chosen random name: no user input reaches the file system path.
    filename = f"{uuid.uuid4().hex}{extension}"
    final_path = FOOD_IMAGE_DIR / filename
    temp_path = final_path.with_suffix(extension + ".part")

    temp_path.write_bytes(data)
    temp_path.replace(final_path)  # atomic: never serve a half-written file

    return FOOD_IMAGE_URL_PREFIX + filename


def delete_uploaded_image(image_url: str | None) -> None:
    """Delete a photo we stored, if `image_url` points at one. External URLs
    and anything that doesn't resolve inside FOOD_IMAGE_DIR are ignored."""
    if not image_url or not image_url.startswith(FOOD_IMAGE_URL_PREFIX):
        return

    name = image_url.removeprefix(FOOD_IMAGE_URL_PREFIX)
    path = (FOOD_IMAGE_DIR / name).resolve()

    # Guard against "../" tricks in a stored value.
    if path.parent != FOOD_IMAGE_DIR.resolve():
        return

    try:
        path.unlink(missing_ok=True)
    except OSError as e:
        print(f"⚠️  Could not delete old image {path}: {e}")
