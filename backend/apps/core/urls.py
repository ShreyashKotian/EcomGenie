from django.urls import path

from .views import CspReportView

app_name = "core"

urlpatterns = [
    path("csp-reports/", CspReportView.as_view(), name="csp-reports"),
]
