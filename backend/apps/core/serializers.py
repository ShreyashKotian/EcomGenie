from __future__ import annotations

from typing import Any

from rest_framework import serializers

from .models import ContactInquiry, StoreSettings


class SiteConfigSerializer(serializers.ModelSerializer):
    """Public storefront configuration DTO for GET /api/site-config/ (CONTRACTS.md §5.5)."""

    policies = serializers.SerializerMethodField()

    class Meta:
        model = StoreSettings
        fields = (
            "brand_name",
            "tagline",
            "short_description",
            "logo_text",
            "logo_url",
            "primary_color",
            "accent_color",
            "currency_code",
            "currency_symbol",
            "country_name",
            "hero_eyebrow",
            "hero_headline",
            "hero_subtitle",
            "hero_primary_cta_label",
            "hero_secondary_cta_label",
            "about_headline",
            "about_intro",
            "about_story",
            "established_year",
            "founder_name",
            "founder_role",
            "founder_quote",
            "about_mission",
            "about_vision",
            "about_values",
            "why_choose_us",
            "achievements",
            "official_email",
            "support_email",
            "support_phone",
            "whatsapp_number",
            "is_online_only",
            "physical_address",
            "operating_hours",
            "support_hours_note",
            "google_maps_url",
            "enable_contact_form",
            "social_links",
            "footer_copyright_name",
            "footer_note",
            "show_payment_icons",
            "supported_payment_methods",
            "show_author_credit",
            "author_name",
            "author_url",
            "author_linkedin_url",
            "author_code360_url",
            "seo_title",
            "seo_description",
            "shipping_notice",
            "policies",
            "updated_at",
        )
        read_only_fields = fields

    def get_policies(self, obj: StoreSettings) -> dict[str, str]:
        return {
            "privacy": obj.privacy_policy,
            "terms": obj.terms_and_conditions,
            "shipping": obj.shipping_policy,
            "refund": obj.refund_policy,
        }


class ContactInquiryCreateSerializer(serializers.ModelSerializer):
    """Validates and persists public inquiries for POST /api/contact/ (CONTRACTS.md §5.5)."""

    phone = serializers.CharField(
        max_length=32, required=False, allow_blank=True, allow_null=True, default=""
    )
    message = serializers.CharField(max_length=3000)
    website = serializers.CharField(
        write_only=True, required=False, allow_blank=True, default=""
    )

    class Meta:
        model = ContactInquiry
        fields = ("full_name", "email", "phone", "subject", "message", "website")

    def validate_phone(self, value: str | None) -> str:
        return value or ""

    def validate_website(self, value: str) -> str:
        if value and value.strip():
            raise serializers.ValidationError("Invalid submission.")
        return ""

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if not StoreSettings.get_solo().enable_contact_form:
            raise serializers.ValidationError("The contact form is currently disabled.")
        return attrs

    def create(self, validated_data: dict[str, Any]) -> ContactInquiry:
        validated_data.pop("website", None)
        validated_data["phone"] = validated_data.get("phone") or ""
        return ContactInquiry.objects.create(**validated_data)
