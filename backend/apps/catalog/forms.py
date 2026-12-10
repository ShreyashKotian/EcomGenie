from __future__ import annotations

import io
from urllib.parse import urlsplit

from django import forms
from django.core.exceptions import ValidationError

from .models import Product, ProductVariant
from .validators import (
    upload_reencoded_product_image,
    validate_and_reencode_product_image,
)

MAX_IMAGE_URL_LENGTH = 500


def _validate_product_image_url(value: str) -> str:
    """
    Validates that an image URL is either a local `/products/...` path or an
    `https://...` URL, rejecting `javascript:`, `data:`, `http://`, and unsafe schemes.
    """
    url = value.strip()
    if not url:
        raise ValidationError("Image URL must not be blank.")
    if len(url) > MAX_IMAGE_URL_LENGTH:
        raise ValidationError(
            f"Image URL must not exceed {MAX_IMAGE_URL_LENGTH} characters."
        )
    if any(ch.isspace() or ord(ch) < 32 for ch in url):
        raise ValidationError(
            "Image URL must not contain whitespace or control characters."
        )

    if url.startswith("/products/"):
        segments = url.split("/")
        if "\\" in url or ".." in segments or len(url) <= len("/products/"):
            raise ValidationError("Invalid local product image path.")
        return url

    parsed = urlsplit(url)
    if parsed.scheme.lower() == "https" and parsed.netloc and parsed.hostname:
        return url

    raise ValidationError(
        "Image URL must be an https:// URL or a /products/... local path."
    )


class ProductAdminForm(forms.ModelForm):
    """
    Staff Product form integrating the 5-stage verified Cloudinary upload pipeline.
    Stages 1-4 run during field cleaning; Stage 5 runs only after all model fields validate.
    """

    image_upload = forms.FileField(
        required=False,
        label="Upload Product Image",
        help_text=(
            "Optional. Accepts .jpg, .jpeg, .png, or .webp up to 5 MB and 4096x4096 px. "
            "Automatically re-encoded and uploaded to Cloudinary."
        ),
    )

    class Meta:
        model = Product
        fields = (
            "category",
            "title",
            "slug",
            "description",
            "base_price",
            "image_upload",
            "primary_image_url",
            "gallery_images",
            "cloudinary_public_id",
            "is_active",
        )

    def clean_image_upload(self):
        uploaded = self.cleaned_data.get("image_upload")
        self._reencoded_image_buffer: io.BytesIO | None = None
        if uploaded:
            self._reencoded_image_buffer = validate_and_reencode_product_image(uploaded)
        return uploaded

    def clean_primary_image_url(self) -> str:
        value = (self.cleaned_data.get("primary_image_url") or "").strip()
        if not value:
            return ""
        return _validate_product_image_url(value)

    def clean_gallery_images(self) -> list[str]:
        raw = self.cleaned_data.get("gallery_images")
        if raw in (None, ""):
            return []
        if not isinstance(raw, list):
            raise ValidationError("Gallery images must be a JSON array of image URLs.")
        cleaned: list[str] = []
        for idx, entry in enumerate(raw):
            if not isinstance(entry, str) or not entry.strip():
                raise ValidationError(
                    f"Gallery image at index {idx} must be a non-empty URL string."
                )
            cleaned.append(_validate_product_image_url(entry))
        return cleaned

    def _post_clean(self) -> None:
        super()._post_clean()
        clean_buffer = getattr(self, "_reencoded_image_buffer", None)
        if not self._errors and clean_buffer is not None:
            try:
                upload_data = upload_reencoded_product_image(clean_buffer)
            except ValidationError as exc:
                self.add_error("image_upload", exc)
                return

            primary_url = upload_data["primary_image_url"]
            public_id = upload_data["cloudinary_public_id"]
            self.instance.primary_image_url = primary_url
            self.instance.cloudinary_public_id = public_id
            self.cleaned_data["primary_image_url"] = primary_url
            self.cleaned_data["cloudinary_public_id"] = public_id
            if not self.cleaned_data.get("gallery_images"):
                self.instance.gallery_images = [primary_url]
                self.cleaned_data["gallery_images"] = [primary_url]


class ProductVariantAdminForm(forms.ModelForm):
    """Staff variant inline form validating optional variant image URLs."""

    class Meta:
        model = ProductVariant
        fields = ("sku", "size", "color", "price", "stock", "image_url", "is_active")

    def clean_image_url(self) -> str:
        value = (self.cleaned_data.get("image_url") or "").strip()
        if not value:
            return ""
        return _validate_product_image_url(value)
