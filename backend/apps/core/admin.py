from __future__ import annotations

from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.contrib.filters.admin import RangeDateFilter
from unfold.decorators import display

from .models import ContactInquiry, StoreSettings


@admin.register(StoreSettings)
class StoreSettingsAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    readonly_fields = ("id", "singleton_key", "updated_at")

    fieldsets = (
        (
            "Business & Branding",
            {
                "classes": ["tab"],
                "fields": (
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
                ),
            },
        ),
        (
            "Homepage Hero",
            {
                "classes": ["tab"],
                "fields": (
                    "hero_eyebrow",
                    "hero_headline",
                    "hero_subtitle",
                    "hero_primary_cta_label",
                    "hero_secondary_cta_label",
                ),
            },
        ),
        (
            "About Us",
            {
                "classes": ["tab"],
                "fields": (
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
                ),
            },
        ),
        (
            "Contact & Support",
            {
                "classes": ["tab"],
                "fields": (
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
                ),
            },
        ),
        (
            "Social & Footer",
            {
                "classes": ["tab"],
                "fields": (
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
                ),
            },
        ),
        (
            "SEO, Shipping & Policies",
            {
                "classes": ["tab"],
                "fields": (
                    "seo_title",
                    "seo_description",
                    "shipping_notice",
                    "privacy_policy",
                    "terms_and_conditions",
                    "shipping_policy",
                    "refund_policy",
                    "updated_at",
                ),
            },
        ),
    )

    def has_add_permission(self, request) -> bool:
        return not StoreSettings.objects.exists()

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def changelist_view(self, request, extra_context=None):
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        solo = StoreSettings.get_solo()
        return redirect(reverse("admin:core_storesettings_change", args=[solo.pk]))


@admin.register(ContactInquiry)
class ContactInquiryAdmin(UnfoldModelAdmin):
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True

    list_display = (
        "subject",
        "full_name",
        "email",
        "phone",
        "status_badge",
        "created_at",
    )
    list_display_links = ("subject",)
    list_filter = (
        "status",
        ("created_at", RangeDateFilter),
    )
    search_fields = ("full_name", "email", "subject", "message")
    readonly_fields = (
        "id",
        "full_name",
        "email",
        "phone",
        "subject",
        "message",
        "created_at",
        "updated_at",
    )

    @display(
        description="Status",
        ordering="status",
        label={
            ContactInquiry.Status.NEW: "warning",
            ContactInquiry.Status.IN_PROGRESS: "info",
            ContactInquiry.Status.RESOLVED: "success",
        },
    )
    def status_badge(self, obj: ContactInquiry) -> tuple[str, str]:
        return obj.status, obj.get_status_display()
