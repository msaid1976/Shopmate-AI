"""Normalize MongoDB product images into JSON-safe browser data URLs."""

import base64
from typing import Any


async def encode_upload_to_base64(upload_file: Any) -> tuple[str, str]:
    """Read an uploaded image and return its Base64 payload and media type."""
    image_data = await upload_file.read()
    base64_image = base64.b64encode(image_data).decode("ascii")
    content_type = upload_file.content_type or "image/jpeg"
    return base64_image, content_type


def to_data_url(image_data: str | bytes, content_type: str) -> str:
    """Build a data URL from either base64 text or MongoDB binary data."""
    if isinstance(image_data, bytes):
        image_data = base64.b64encode(image_data).decode("ascii")
    return f"data:{content_type};base64,{image_data}"


def resolve_image_field(document: dict) -> None:
    """
    Mutate ``document`` in place, handling both the project's legacy flat
    fields and Atlas documents shaped like ``image: {data, contentType, ...}``.
    Raw binary must never be returned to FastAPI's JSON encoder.
    """
    image: Any = document.get("image")

    if isinstance(image, dict):
        image_data = image.get("data") or image.get("image_data")
        content_type = (
            image.get("contentType")
            or image.get("content_type")
            or document.get("image_content_type")
            or "image/jpeg"
        )
        if isinstance(image.get("url"), str) and image["url"].startswith(("http://", "https://")):
            document["image"] = image["url"]
        elif image_data:
            document["image"] = to_data_url(image_data, content_type)
        else:
            document.pop("image", None)
    elif isinstance(image, bytes):
        document["image"] = to_data_url(image, document.get("image_content_type") or "image/jpeg")
    elif not (isinstance(image, str) and image.startswith(("http://", "https://", "data:"))):
        if document.get("image_data") and document.get("image_content_type"):
            document["image"] = to_data_url(document["image_data"], document["image_content_type"])
        else:
            document.pop("image", None)

    document.pop("image_data", None)
    document.pop("image_content_type", None)
