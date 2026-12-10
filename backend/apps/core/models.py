from __future__ import annotations

import re
import uuid
from typing import Any

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, URLValidator
from django.db import models

HEX_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
_HTTPS_URL_VALIDATOR = URLValidator(schemes=["https"])

_DEFAULT_PRIVACY_POLICY = (
    "[DRAFT — Pending Legal Review]\n\n"
    "We collect only the information necessary to process your orders, communicate "
    "fulfillment updates, and respond to support inquiries. Payment details are processed "
    "securely by our payment gateway partners and are never stored on our servers. "
    "Contact our support email for data access or deletion requests."
)

_DEFAULT_TERMS_AND_CONDITIONS = (
    "[DRAFT — Pending Legal Review]\n\n"
    "By placing an order on this storefront, you agree to provide accurate shipping and "
    "contact details. All product prices are listed in the configured store currency and "
    "availability is verified atomically at checkout. Orders that remain unpaid past their "
    "reservation window are automatically cancelled."
)

_DEFAULT_SHIPPING_POLICY = (
    "[DRAFT — Pending Legal Review]\n\n"
    "Orders are processed within 1–2 business days (excluding Sundays and public holidays). "
    "Standard delivery across India typically takes 3–6 business days depending on your "
    "destination pin code. Tracking details are shared once your order is dispatched."
)

_DEFAULT_REFUND_POLICY = (
    "[DRAFT — Pending Legal Review]\n\n"
    "Eligible unused items in original packaging may be requested for return or refund "
    "within 7 days of delivery. Approved refunds are issued back to the original payment "
    "method within 5–7 business days. Please reach out to support with your order number."
)


def _default_about_values() -> list[dict[str, str]]:
    return [
        {
            "title": "Honest Craftsmanship",
            "description": "Carefully vetted essentials designed for daily durability and utility.",
        },
        {
            "title": "Transparent Pricing",
            "description": "Clear INR pricing with no hidden checkout surprises.",
        },
        {
            "title": "Reliable Fulfillment",
            "description": "Real-time inventory checks so what you order is truly in stock.",
        },
    ]


def _default_why_choose_us() -> list[dict[str, str]]:
    return [
        {
            "title": "Atomic Inventory Accuracy",
            "description": "Live stock validation prevents overselling during checkout.",
        },
        {
            "title": "Secure Payments",
            "description": "Verified gateway checkout supporting UPI, cards, and netbanking.",
        },
        {
            "title": "Dedicated Support",
            "description": "Prompt assistance via email and WhatsApp during business hours.",
        },
    ]


def _default_payment_methods() -> list[str]:
    return ["UPI", "Cards", "NetBanking", "Razorpay"]


class StoreSettings(models.Model):
    """
    Singleton store configuration powering public branding, contact details,
    policies, SEO metadata, and storefront display settings.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    singleton_key = models.CharField(
        max_length=16, unique=True, default="default", editable=False
    )

    # Branding & Theme
    brand_name = models.CharField(max_length=120, default="SK")
    tagline = models.CharField(max_length=200, default="Modern Essentials Store")
    short_description = models.TextField(
        blank=True,
        default="Curated everyday essentials crafted with transparent INR pricing and reliable delivery.",
    )
    logo_text = models.CharField(max_length=32, default="SK")
    logo_url = models.CharField(max_length=500, blank=True, default="")
    primary_color = models.CharField(max_length=7, default="#1e293b")
    accent_color = models.CharField(max_length=7, default="#4338ca")
    currency_code = models.CharField(max_length=3, default="INR")
    currency_symbol = models.CharField(max_length=8, default="₹")
    country_name = models.CharField(max_length=80, default="India")

    # Hero Section
    hero_eyebrow = models.CharField(
        max_length=120, blank=True, default="NEW SEASON ESSENTIALS"
    )
    hero_headline = models.CharField(
        max_length=200, default="Thoughtful essentials for everyday living."
    )
    hero_subtitle = models.TextField(
        blank=True,
        default="Discover durable design, verified INR pricing, and atomic live inventory.",
    )
    hero_primary_cta_label = models.CharField(max_length=60, default="Shop Collection")
    hero_secondary_cta_label = models.CharField(max_length=60, default="Our Story")

    # About Section
    about_headline = models.CharField(
        max_length=200,
        default="Built for quality, transparency, and everyday reliability.",
    )
    about_intro = models.TextField(
        blank=True,
        default="SK Store brings together thoughtfully selected essentials with straightforward pricing and dependable fulfillment across India.",
    )
    about_story = models.TextField(
        blank=True,
        default="We started with a simple goal: make everyday shopping calm, predictable, and honest—backed by real-time stock checks and secure payments.",
    )
    established_year = models.PositiveIntegerField(null=True, blank=True, default=None)
    founder_name = models.CharField(max_length=120, blank=True, default="")
    founder_role = models.CharField(max_length=120, blank=True, default="")
    founder_quote = models.TextField(blank=True, default="")
    about_mission = models.TextField(
        blank=True,
        default="Deliver well-crafted essentials with clear pricing, live inventory accuracy, and responsive support.",
    )
    about_vision = models.TextField(
        blank=True,
        default="Set a dependable standard for modern direct-to-consumer retail.",
    )
    about_values = models.JSONField(default=_default_about_values, blank=True)
    why_choose_us = models.JSONField(default=_default_why_choose_us, blank=True)
    achievements = models.JSONField(default=list, blank=True)

    # Contact & Support
    official_email = models.EmailField(default="hello@example.com")
    support_email = models.EmailField(default="support@example.com")
    support_phone = models.CharField(
        max_length=32, blank=True, default="+91 98765 43210"
    )
    whatsapp_number = models.CharField(
        max_length=20, blank=True, default="919876543210"
    )
    is_online_only = models.BooleanField(default=True)
    physical_address = models.TextField(blank=True, default="")
    operating_hours = models.CharField(
        max_length=160, blank=True, default="Mon – Sat, 10:00 AM – 6:00 PM IST"
    )
    support_hours_note = models.CharField(
        max_length=200,
        blank=True,
        default="We typically respond to inquiries within 1 business day.",
    )
    google_maps_url = models.CharField(max_length=500, blank=True, default="")
    enable_contact_form = models.BooleanField(default=True)
    social_links = models.JSONField(default=dict, blank=True)

    # Footer & Author Credit
    footer_copyright_name = models.CharField(max_length=120, default="SK Store")
    footer_note = models.CharField(
        max_length=240,
        blank=True,
        default="Verified INR Pricing & Atomic Inventory • Secure Checkout",
    )
    show_payment_icons = models.BooleanField(default=True)
    supported_payment_methods = models.JSONField(
        default=_default_payment_methods, blank=True
    )
    show_author_credit = models.BooleanField(default=True)
    author_name = models.CharField(max_length=120, blank=True, default="ShreyashK")
    author_url = models.CharField(
        max_length=500, blank=True, default="https://shreyashkotian.vercel.app"
    )
    author_linkedin_url = models.CharField(
        max_length=500,
        blank=True,
        default="https://www.linkedin.com/in/shreyashkotian",
    )
    author_code360_url = models.CharField(
        max_length=500,
        blank=True,
        default="https://www.naukri.com/code360/profile/9a5d3fa0-9066-49ff-bafb-f97b25cacc33",
    )

    # SEO & Policies
    seo_title = models.CharField(
        max_length=160, blank=True, default="SK Store — Modern Essentials"
    )
    seo_description = models.CharField(
        max_length=320,
        blank=True,
        default="Shop modern essentials with verified INR pricing, real-time stock, and secure checkout.",
    )
    shipping_notice = models.CharField(
        max_length=240,
        blank=True,
        default="Standard shipping across India in 3–6 business days.",
    )
    privacy_policy = models.TextField(blank=True, default=_DEFAULT_PRIVACY_POLICY)
    terms_and_conditions = models.TextField(
        blank=True, default=_DEFAULT_TERMS_AND_CONDITIONS
    )
    shipping_policy = models.TextField(blank=True, default=_DEFAULT_SHIPPING_POLICY)
    refund_policy = models.TextField(blank=True, default=_DEFAULT_REFUND_POLICY)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "store settings"
        verbose_name_plural = "store settings"

    def __str__(self) -> str:
        return f"{self.brand_name} Settings"

    @staticmethod
    def _validate_https_url(value: Any, label: str) -> list[str]:
        if not isinstance(value, str):
            return [f"{label} must be a string URL."]
        if value == "":
            return []
        try:
            _HTTPS_URL_VALIDATOR(value)
        except ValidationError:
            return [f"{label} must be a valid https:// URL."]
        return []

    def clean(self) -> None:
        super().clean()
        errors: dict[str, list[str]] = {}

        for color_field in ("primary_color", "accent_color"):
            val = getattr(self, color_field, "")
            if not isinstance(val, str) or not HEX_COLOR_RE.match(val):
                errors[color_field] = [
                    "Must be a valid 6-digit hex color matching ^#[0-9a-fA-F]{6}$."
                ]

        for url_field in (
            "logo_url",
            "google_maps_url",
            "author_url",
            "author_linkedin_url",
            "author_code360_url",
        ):
            field_errors = self._validate_https_url(
                getattr(self, url_field, ""), url_field
            )
            if field_errors:
                errors[url_field] = field_errors

        if not isinstance(self.social_links, dict):
            errors["social_links"] = ["social_links must be a JSON object."]
        else:
            social_errors: list[str] = []
            for platform, url in self.social_links.items():
                if not isinstance(platform, str) or not platform.strip():
                    social_errors.append("Social link keys must be non-empty strings.")
                    continue
                social_errors.extend(
                    self._validate_https_url(url, f"social_links[{platform}]")
                )
            if social_errors:
                errors["social_links"] = social_errors

        for list_field in (
            "about_values",
            "why_choose_us",
            "achievements",
            "supported_payment_methods",
        ):
            if not isinstance(getattr(self, list_field), list):
                errors[list_field] = [f"{list_field} must be a JSON array."]

        if errors:
            raise ValidationError(errors)

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.singleton_key = "default"
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> StoreSettings:
        obj, _ = cls.objects.get_or_create(singleton_key="default")
        return obj


class ContactInquiry(models.Model):
    """Customer inquiry submitted through the public storefront contact endpoint."""

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=32, blank=True, default="")
    subject = models.CharField(max_length=200)
    message = models.TextField(
        max_length=3000, validators=[MaxLengthValidator(3000)]
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    staff_notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "contact inquiries"

    def __str__(self) -> str:
        return f"{self.subject} ({self.email})"
