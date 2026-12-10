from __future__ import annotations

import io
import struct
import warnings
import zlib
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from unfold.contrib.filters.admin import RangeDateFilter, RangeNumericFilter

from apps.catalog.admin import ProductAdmin, ProductVariantInline
from apps.catalog.forms import ProductAdminForm
from apps.catalog.models import Category, Product
from apps.catalog.validators import (
    MAX_IMAGE_PIXELS,
    MAX_UPLOAD_SIZE_BYTES,
    validate_and_reencode_product_image,
    validate_and_upload_product_image,
)


def _make_image_bytes(
    fmt: str = "PNG",
    size: tuple[int, int] = (64, 64),
    mode: str = "RGB",
    color: tuple = (40, 120, 200),
    exif_bytes: bytes | None = None,
) -> bytes:
    buf = io.BytesIO()
    img = Image.new(mode, size, color)
    save_kwargs = {"format": fmt}
    if exif_bytes is not None:
        save_kwargs["exif"] = exif_bytes
    img.save(buf, **save_kwargs)
    return buf.getvalue()


def _make_minimal_png_with_header_dimensions(width: int, height: int) -> bytes:
    """Crafts a tiny PNG whose IHDR declares arbitrary dimensions without allocating big buffers."""

    def _chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    signature = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat_data = zlib.compress(b"\x00\x00\x00\x00")
    return (
        signature
        + _chunk(b"IHDR", ihdr_data)
        + _chunk(b"IDAT", idat_data)
        + _chunk(b"IEND", b"")
    )


class TestUploadValidatorPipeline:
    def test_stage_1_enforces_five_megabyte_size_cap_and_non_empty(self):
        empty = SimpleUploadedFile("empty.png", b"", content_type="image/png")
        with pytest.raises(ValidationError, match="empty"):
            validate_and_reencode_product_image(empty)

        valid_head = _make_image_bytes("PNG", size=(16, 16))
        oversized_bytes = valid_head + (
            b"\x00" * (MAX_UPLOAD_SIZE_BYTES - len(valid_head) + 1)
        )
        oversized = SimpleUploadedFile(
            "huge.png", oversized_bytes, content_type="image/png"
        )
        with pytest.raises(ValidationError, match="5 MB"):
            validate_and_reencode_product_image(oversized)

    @pytest.mark.parametrize(
        "bad_name",
        ["vector.svg", "script.SVG", "anim.gif", "bitmap.bmp", "shell.php", "noext"],
    )
    def test_stage_2_rejects_disallowed_extensions(self, bad_name: str):
        png_bytes = _make_image_bytes("PNG")
        uploaded = SimpleUploadedFile(bad_name, png_bytes, content_type="image/png")
        with pytest.raises(ValidationError, match="extension"):
            validate_and_reencode_product_image(uploaded)

    def test_stage_3_magic_mime_blocks_disguised_svg_and_non_images(self):
        svg_payload = (
            b'<?xml version="1.0"?>'
            b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">'
            b'<rect width="10" height="10"/></svg>'
        )
        disguised_svg = SimpleUploadedFile(
            "sneaky.png", svg_payload, content_type="image/png"
        )
        with pytest.raises(ValidationError, match="SVG|MIME"):
            validate_and_reencode_product_image(disguised_svg)

        disguised_html = SimpleUploadedFile(
            "fake.jpg",
            b"<html><body><script>alert(1)</script></body></html>",
            content_type="image/jpeg",
        )
        with pytest.raises(ValidationError):
            validate_and_reencode_product_image(disguised_html)

    def test_stage_4_enforces_4096_dimension_and_decompression_bomb_guard_with_scoped_warnings(
        self,
    ):
        assert Image.MAX_IMAGE_PIXELS == MAX_IMAGE_PIXELS == 16_777_216
        filters_before = list(warnings.filters)

        # 1. Header declaring 5000 x 5000 (25M pixels > 16,777,216) triggers bomb guard before pixel decode
        bomb_png = _make_minimal_png_with_header_dimensions(5000, 5000)
        bomb_file = SimpleUploadedFile("bomb.png", bomb_png, content_type="image/png")
        with pytest.raises(ValidationError, match="4096x4096|decompression"):
            validate_and_reencode_product_image(bomb_file)

        # 2. Header declaring 4097 x 10 (pixels < 16.7M, but width > 4096) rejected by header check
        wide_png = _make_minimal_png_with_header_dimensions(4097, 10)
        wide_file = SimpleUploadedFile("wide.png", wide_png, content_type="image/png")
        with pytest.raises(ValidationError, match="4096x4096"):
            validate_and_reencode_product_image(wide_file)

        # Verify warnings.catch_warnings() was strictly scoped and did not mutate global filters
        assert list(warnings.filters) == filters_before

    def test_stage_4_rejects_corrupted_image_bytes(self):
        valid_png = _make_image_bytes("PNG", size=(32, 32))
        corrupted = valid_png[:-18]  # Truncate IDAT/IEND chunks
        bad_file = SimpleUploadedFile(
            "corrupt.png", corrupted, content_type="image/png"
        )
        with pytest.raises(ValidationError, match="corrupted|valid"):
            validate_and_reencode_product_image(bad_file)

    @pytest.mark.parametrize(
        ("filename", "pil_fmt"),
        [
            ("photo.jpg", "JPEG"),
            ("photo.JPEG", "JPEG"),
            ("graphic.png", "PNG"),
            ("modern.webp", "WEBP"),
        ],
    )
    def test_stage_4_reencodes_fresh_buffer_stripping_polyglot_tail_and_exif(
        self, filename: str, pil_fmt: str
    ):
        exif = Image.Exif()
        exif[0x010E] = "Malicious EXIF Description"
        raw_bytes = _make_image_bytes(
            pil_fmt,
            size=(48, 48),
            exif_bytes=exif.tobytes() if pil_fmt in ("JPEG", "PNG", "WEBP") else None,
        )
        polyglot_payload = raw_bytes + b"<?php system($_GET['cmd']); ?><script>alert(1)</script>"
        uploaded = SimpleUploadedFile(
            filename, polyglot_payload, content_type="application/octet-stream"
        )

        clean_buf = validate_and_reencode_product_image(uploaded)
        clean_bytes = clean_buf.getvalue()

        assert b"<script>" not in clean_bytes
        assert b"<?php" not in clean_bytes
        assert b"Malicious EXIF" not in clean_bytes

        with Image.open(io.BytesIO(clean_bytes)) as reopened:
            assert reopened.size == (48, 48)
            assert reopened.format == pil_fmt
            assert len(reopened.getexif()) == 0

    @override_settings(CLOUDINARY_CLOUD_NAME="ecom-test-cloud")
    @patch("apps.catalog.validators.cloudinary.uploader.upload")
    def test_stage_5_uploads_clean_buffer_to_cloudinary_with_locked_params(
        self, mock_upload
    ):
        mock_upload.return_value = {
            "public_id": "products/supima_tee_abc123",
            "secure_url": "https://res.cloudinary.com/ecom-test-cloud/image/upload/v1/products/supima_tee_abc123.webp",
        }
        uploaded = SimpleUploadedFile(
            "tee.webp", _make_image_bytes("WEBP", size=(80, 80)), content_type="image/webp"
        )

        result = validate_and_upload_product_image(uploaded)

        assert mock_upload.call_count == 1
        args, kwargs = mock_upload.call_args
        assert isinstance(args[0], io.BytesIO)
        assert kwargs == {
            "folder": "products/",
            "resource_type": "image",
            "allowed_formats": ["jpg", "png", "webp"],
            "unique_filename": True,
        }
        assert result == {
            "cloudinary_public_id": "products/supima_tee_abc123",
            "primary_image_url": (
                "https://res.cloudinary.com/ecom-test-cloud/image/upload/"
                "f_auto,q_auto,w_800/products/supima_tee_abc123"
            ),
        }


@pytest.mark.django_db
class TestProductAdminAndForm:
    def test_product_admin_registration_and_inline_configuration(self):
        registered_admin = admin.site._registry.get(Product)
        assert isinstance(registered_admin, ProductAdmin)
        assert registered_admin.form is ProductAdminForm
        assert ProductVariantInline in registered_admin.inlines
        assert registered_admin.search_fields == ("title", "slug", "variants__sku")
        assert registered_admin.list_filter == (
            "is_active",
            "category",
            ("base_price", RangeNumericFilter),
            ("created_at", RangeDateFilter),
        )
        assert ProductVariantInline.tab is True
        assert registered_admin.prepopulated_fields == {"slug": ("title",)}

    @override_settings(CLOUDINARY_CLOUD_NAME="ecom-test-cloud")
    @patch("apps.catalog.validators.cloudinary.uploader.upload")
    def test_product_admin_form_populates_cloudinary_fields_on_valid_upload(
        self, mock_upload
    ):
        mock_upload.return_value = {
            "public_id": "products/linen_shirt_99",
            "secure_url": "https://res.cloudinary.com/ecom-test-cloud/image/upload/v1/products/linen_shirt_99.jpg",
        }
        category = Category.objects.create(name="Shirts", slug="admin-shirts")
        uploaded = SimpleUploadedFile(
            "shirt.jpg", _make_image_bytes("JPEG", size=(60, 60)), content_type="image/jpeg"
        )

        form = ProductAdminForm(
            data={
                "category": str(category.id),
                "title": "Linen Camp Shirt",
                "slug": "linen-camp-shirt",
                "description": "100% flax linen.",
                "base_price": "2299.00",
                "is_active": True,
            },
            files={"image_upload": uploaded},
        )
        assert form.is_valid(), form.errors
        product = form.save()

        assert mock_upload.call_count == 1
        assert product.cloudinary_public_id == "products/linen_shirt_99"
        assert product.primary_image_url == (
            "https://res.cloudinary.com/ecom-test-cloud/image/upload/"
            "f_auto,q_auto,w_800/products/linen_shirt_99"
        )

    @patch("apps.catalog.validators.cloudinary.uploader.upload")
    def test_product_admin_form_skips_cloudinary_when_optional_or_invalid(
        self, mock_upload
    ):
        category = Category.objects.create(name="Bags", slug="admin-bags")

        # 1. Optional upload omitted -> valid save, zero Cloudinary calls
        no_file_form = ProductAdminForm(
            data={
                "category": str(category.id),
                "title": "Canvas Tote",
                "slug": "canvas-tote",
                "description": "Heavyweight canvas.",
                "base_price": Decimal("1499.00"),
                "is_active": True,
            }
        )
        assert no_file_form.is_valid(), no_file_form.errors
        no_file_form.save()
        assert mock_upload.call_count == 0

        # 2. Valid image + duplicate slug -> model validation fails BEFORE Cloudinary upload
        valid_img = SimpleUploadedFile(
            "tote.png", _make_image_bytes("PNG"), content_type="image/png"
        )
        dup_slug_form = ProductAdminForm(
            data={
                "category": str(category.id),
                "title": "Canvas Tote Duplicate",
                "slug": "canvas-tote",  # Duplicate!
                "description": "",
                "base_price": "1499.00",
                "is_active": True,
            },
            files={"image_upload": valid_img},
        )
        assert dup_slug_form.is_valid() is False
        assert "slug" in dup_slug_form.errors
        assert mock_upload.call_count == 0

    def test_stage_3_fallback_sniffer_works_without_libmagic(self):
        png_bytes = _make_image_bytes("PNG", size=(24, 24))
        webp_bytes = _make_image_bytes("WEBP", size=(24, 24))
        svg_bytes = b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'

        with patch("apps.catalog.validators.magic", None):
            assert validate_and_reencode_product_image(
                SimpleUploadedFile("ok.png", png_bytes, content_type="image/png")
            ).getvalue()
            assert validate_and_reencode_product_image(
                SimpleUploadedFile("ok.webp", webp_bytes, content_type="image/webp")
            ).getvalue()
            with pytest.raises(ValidationError, match="SVG|MIME"):
                validate_and_reencode_product_image(
                    SimpleUploadedFile("bad.png", svg_bytes, content_type="image/png")
                )
            with pytest.raises(ValidationError, match="Invalid file MIME"):
                validate_and_reencode_product_image(
                    SimpleUploadedFile("bad.jpg", b"<html>hello</html>", content_type="image/jpeg")
                )
