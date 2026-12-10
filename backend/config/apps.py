from django.contrib.admin.apps import AdminConfig


class CustomAdminConfig(AdminConfig):
    default_site = "config.admin.EnforceOTPAdminSite"

    def ready(self):
        # unfold.apps.DefaultAppConfig.ready() overwrites admin.site with a plain
        # UnfoldAdminSite before CustomAdminConfig runs; re-bind our OTP-enforcing
        # Unfold site prior to autodiscover() so all models register on it.
        from django.contrib import admin
        from django.contrib.admin import sites
        from django.utils.module_loading import import_string

        site = import_string(self.default_site)()
        admin.site = site
        sites.site = site
        super().ready()
