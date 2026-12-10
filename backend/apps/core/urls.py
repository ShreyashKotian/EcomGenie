from django.urls import path

from .views import ContactInquiryCreateView, CspReportView, SiteConfigView

app_name = "core"

urlpatterns = [
    path("csp-reports/", CspReportView.as_view(), name="csp-reports"),
    path("site-config/", SiteConfigView.as_view(), name="site-config"),
    path("contact/", ContactInquiryCreateView.as_view(), name="contact"),
]
