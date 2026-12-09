from django.shortcuts import redirect
from django.urls import reverse
from django_otp import user_has_device
from two_factor.admin import AdminSiteOTPRequired


class EnforceOTPAdminSite(AdminSiteOTPRequired):
    """Enforces staff TOTP verification without weakening super().has_permission()."""

    def has_permission(self, request):
        return super().has_permission(request)

    def login(self, request, extra_context=None):
        if (
            request.user.is_authenticated
            and request.user.is_active
            and request.user.is_staff
        ):
            if not user_has_device(request.user):
                return redirect(reverse("two_factor:setup"))
        return super().login(request, extra_context=extra_context)
