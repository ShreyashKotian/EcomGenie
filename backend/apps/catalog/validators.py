from __future__ import annotations

import io
import warnings
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import cloudinary
import cloudinary.exceptions
import cloudinary.uploader

try:
    import magic
except (ImportError, OSError):
    # Render native Python images omit OS libmagic; binary header sniffing remains enforced.
    magic = None  # type: ignore[assignment]

from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

MAX_UPLOAD_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB hard cap
MAX_IMAGE_DIMENSION = 4096
MAX_IMAGE_PIXELS = MAX_IMAGE_DIMENSION * MAX_IMAGE_DIMENSION  # 16_777_216

ALLOWED_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
ALLOWED_MIME_TYPES = frozenset({"image/jpeg", "image/png", "image/webp"})
BLOCKED_MIME_TYPES = frozenset({"image/svg+xml", "text/xml", "application/xml"})

MIME_TO_PIL_FORMAT: dict[str, tuple[str, str]] = {
    "image/jpeg": ("JPEG", "jpg"),
    "image/png": ("PNG", "png"),
    "image/webp": ("WEBP", "webp"),
}


def _sniff_image_mime(head: bytes) -> str:
    """Fallback binary signature check when OS libmagic is absent."""
    snippet = head[:512].lstrip().lower()
    if b"<svg" in snippet or snippet.startswith(b"<?xml"):
        return "image/svg+xml"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    return ""

# Module-level Pillow pixel ceiling against decompression bombs (Blueprint §4.4)
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def _strip_metadata_and_copy_pixels(img: Image.Image, pil_format: str) -> Image.Image:
    """
    Copies only raw decoded raster pixels into a brand-new Pillow Image buffer,
    stripping EXIF, XMP, ICC profiles, comments, and trailing polyglot payloads.
    """
    if pil_format == "JPEG":
        converted = img.convert("RGB") if img.mode not in ("RGB", "L") else img.copy()
    else:
        has_alpha = "A" in img.getbands() or "transparency" in img.info
        target_mode = "RGBA" if has_alpha else "RGB"
        converted = img.convert(target_mode) if img.mode != target_mode else img.copy()

    return Image.frombytes(converted.mode, converted.size, converted.tobytes())


def validate_and_reencode_product_image(uploaded_file: Any) -> io.BytesIO:
    """
    Executes Stages 1-4 of the pre-upload media security pipeline (Blueprint §4.4):
      1. Size cap (<= 5 MB, > 0 bytes)
      2. Extension whitelist ({.jpg, .jpeg, .png, .webp})
      3. Magic-byte MIME verification via python-magic (explicitly blocking SVG)
      4. Scoped DecompressionBombWarning error filter + MAX_IMAGE_PIXELS=16_777_216
         + <= 4096x4096 header check + verify() + seek(0) + fresh BytesIO re-encode
    """
    if uploaded_file is None:
        raise ValidationError("No image file was provided.")

    file_size = getattr(uploaded_file, "size", None)
    if file_size is None:
        uploaded_file.seek(0, io.SEEK_END)
        file_size = uploaded_file.tell()
        uploaded_file.seek(0)

    if file_size <= 0:
        raise ValidationError("Uploaded image file cannot be empty.")
    if file_size > MAX_UPLOAD_SIZE_BYTES:
        raise ValidationError("Image file size must not exceed 5 MB.")

    filename = getattr(uploaded_file, "name", "") or ""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            "Unsupported file extension. Allowed extensions: .jpg, .jpeg, .png, .webp."
        )

    uploaded_file.seek(0)
    head = uploaded_file.read(2048)
    uploaded_file.seek(0)
    if not head:
        raise ValidationError("Uploaded image file cannot be empty.")

    if magic is not None:
        detected_mime = (magic.from_buffer(head, mime=True) or "").strip().lower()
    else:
        detected_mime = _sniff_image_mime(head)
    if detected_mime in BLOCKED_MIME_TYPES or b"<svg" in head[:512].lower():
        raise ValidationError("SVG uploads are strictly prohibited.")
    if detected_mime not in ALLOWED_MIME_TYPES:
        raise ValidationError(
            f"Invalid file MIME type '{detected_mime}'. Allowed types: JPEG, PNG, WebP."
        )

    pil_format, clean_ext = MIME_TO_PIL_FORMAT[detected_mime]
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)

            uploaded_file.seek(0)
            with Image.open(uploaded_file) as probe_img:
                width, height = probe_img.size
                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or (width * height) > MAX_IMAGE_PIXELS
                ):
                    raise ValidationError(
                        "Image dimensions must not exceed 4096x4096 pixels."
                    )
                probe_img.verify()

            uploaded_file.seek(0)
            with Image.open(uploaded_file) as decode_img:
                width, height = decode_img.size
                if (
                    width <= 0
                    or height <= 0
                    or width > MAX_IMAGE_DIMENSION
                    or height > MAX_IMAGE_DIMENSION
                    or (width * height) > MAX_IMAGE_PIXELS
                ):
                    raise ValidationError(
                        "Image dimensions must not exceed 4096x4096 pixels."
                    )
                decode_img.load()
                clean_img = _strip_metadata_and_copy_pixels(decode_img, pil_format)
    except ValidationError:
        raise
    except (Image.DecompressionBombWarning, Image.DecompressionBombError) as exc:
        raise ValidationError(
            "Image exceeds the 4096x4096 (16,777,216 pixel) decompression safety limit."
        ) from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise ValidationError(
            "Uploaded file is corrupted or is not a valid raster image."
        ) from exc

    clean_buffer = io.BytesIO()
    save_kwargs: dict[str, Any] = {"format": pil_format}
    if pil_format in ("JPEG", "WEBP"):
        save_kwargs["quality"] = 90
    clean_img.save(clean_buffer, **save_kwargs)
    clean_buffer.seek(0)
    clean_buffer.name = f"product.{clean_ext}"
    return clean_buffer


def _build_optimized_cloudinary_url(
    public_id: str, raw_secure_url: str | None = None
) -> str:
    cloud_name = getattr(settings, "CLOUDINARY_CLOUD_NAME", "").strip()
    if not cloud_name and raw_secure_url:
        parsed = urlparse(raw_secure_url)
        parts = [p for p in parsed.path.split("/") if p]
        if parsed.netloc == "res.cloudinary.com" and parts:
            cloud_name = parts[0]

    if cloud_name:
        return (
            f"https://res.cloudinary.com/{cloud_name}/image/upload/"
            f"f_auto,q_auto,w_800/{public_id}"
        )
    return raw_secure_url or ""


def upload_reencoded_product_image(clean_buffer: io.BytesIO) -> dict[str, str]:
    """Stage 5: Uploads a verified, re-encoded BytesIO image buffer to Cloudinary."""
    clean_buffer.seek(0)
    if getattr(settings, "CLOUDINARY_CLOUD_NAME", "").strip():
        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            secure=True,
        )

    try:
        result = cloudinary.uploader.upload(
            clean_buffer,
            folder="products/",
            resource_type="image",
            allowed_formats=["jpg", "png", "webp"],
            unique_filename=True,
        )
    except Exception as exc:
        raise ValidationError(
            "Failed to upload product image to media storage."
        ) from exc

    if not isinstance(result, dict) or not result.get("public_id"):
        raise ValidationError("Media storage returned an invalid upload response.")

    public_id = str(result["public_id"])
    raw_secure_url = str(result.get("secure_url") or result.get("url") or "")
    primary_image_url = _build_optimized_cloudinary_url(public_id, raw_secure_url)
    if not primary_image_url:
        raise ValidationError("Media storage did not return a delivery URL.")

    return {
        "cloudinary_public_id": public_id,
        "primary_image_url": primary_image_url,
    }


def validate_and_upload_product_image(uploaded_file: Any) -> dict[str, str]:
    """Full 5-stage validation, clean re-encode, and Cloudinary upload pipeline."""
    clean_buffer = validate_and_reencode_product_image(uploaded_file)
    return upload_reencoded_product_image(clean_buffer)
