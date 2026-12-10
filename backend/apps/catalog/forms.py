from __future__ import annotations

import io

from django import forms
from django.core.exceptions import ValidationError

from .models import Product
from .validators import (
    upload_reencoded_product_image,
    validate_and_reencode_product_image,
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
            "cloudinary_public_id",
            "is_active",
        )

    def clean_image_upload(self):
        uploaded = self.cleaned_data.get("image_upload")
        self._reencoded_image_buffer: io.BytesIO | None = None
        if uploaded:
            self._reencoded_image_buffer = validate_and_reencode_product_image(uploaded)
        return uploaded

    def _post_clean(self) -> None:
        super()._post_clean()
        clean_buffer = getattr(self, "_reencoded_image_buffer", None)
        if not self._errors and clean_buffer is not None:
            try:
                upload_data = upload_reencoded_product_image(clean_buffer)
            except ValidationError as exc:
                self.add_error("image_upload", exc)
                return

            self.instance.primary_image_url = upload_data["primary_image_url"]
            self.instance.cloudinary_public_id = upload_data["cloudinary_public_id"]
            self.cleaned_data["primary_image_url"] = upload_data["primary_image_url"]
            self.cleaned_data["cloudinary_public_id"] = upload_data[
                "cloudinary_public_id"
            ]
