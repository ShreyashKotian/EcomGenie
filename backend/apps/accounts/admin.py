from __future__ import annotations

from axes.admin import AccessAttemptAdmin as BaseAccessAttemptAdmin
from axes.models import AccessAttempt
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import GroupAdmin as BaseGroupAdmin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Group
from django_otp.plugins.otp_static.admin import StaticDeviceAdmin as BaseStaticDeviceAdmin
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.admin import TOTPDeviceAdmin as BaseTOTPDeviceAdmin
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework_simplejwt.token_blacklist.admin import (
    BlacklistedTokenAdmin as BaseBlacklistedTokenAdmin,
    OutstandingTokenAdmin as BaseOutstandingTokenAdmin,
)
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from unfold.admin import ModelAdmin as UnfoldModelAdmin
from unfold.admin import TabularInline as UnfoldTabularInline
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

from .models import SavedAddress

User = get_user_model()


class SavedAddressInline(UnfoldTabularInline):
    model = SavedAddress
    tab = True
    extra = 0
    fields = (
        "label",
        "full_name",
        "line1",
        "line2",
        "city",
        "state",
        "postal_code",
        "country",
        "phone",
        "is_default",
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin, UnfoldModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm
    inlines = [SavedAddressInline]
    compressed_fields = True
    warn_unsaved_form = True
    list_filter_submit = True

    list_display = (
        "email",
        "username",
        "phone",
        "is_staff",
        "is_active",
        "date_joined",
    )
    list_filter = ("is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("email", "username", "phone", "first_name", "last_name")
    ordering = ("-date_joined",)
    readonly_fields = ("id", "last_login", "date_joined")

    fieldsets = BaseUserAdmin.fieldsets + (
        ("Contact & Identity", {"fields": ("id", "phone")}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("Contact & Identity", {"fields": ("email", "phone")}),
    )


def _reregister_with_unfold(
    model: type,
    base_admin: type[admin.ModelAdmin],
    *,
    name: str,
) -> None:
    if admin.site.is_registered(model):
        admin.site.unregister(model)
    admin_cls = type(
        name,
        (base_admin, UnfoldModelAdmin),
        {
            "compressed_fields": True,
            "warn_unsaved_form": True,
            "list_filter_submit": True,
        },
    )
    admin.site.register(model, admin_cls)


_reregister_with_unfold(Group, BaseGroupAdmin, name="GroupAdmin")
_reregister_with_unfold(TOTPDevice, BaseTOTPDeviceAdmin, name="TOTPDeviceAdmin")
_reregister_with_unfold(StaticDevice, BaseStaticDeviceAdmin, name="StaticDeviceAdmin")
_reregister_with_unfold(AccessAttempt, BaseAccessAttemptAdmin, name="AccessAttemptAdmin")
_reregister_with_unfold(
    OutstandingToken, BaseOutstandingTokenAdmin, name="OutstandingTokenAdmin"
)
_reregister_with_unfold(
    BlacklistedToken, BaseBlacklistedTokenAdmin, name="BlacklistedTokenAdmin"
)
