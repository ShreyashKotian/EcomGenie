from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

User = get_user_model()


@admin.register(User)
class UserAdmin(BaseUserAdmin):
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
