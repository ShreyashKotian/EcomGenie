from __future__ import annotations

import io
import logging
from typing import Any

from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import StoreSettings
from .serializers import ContactInquiryCreateSerializer, SiteConfigSerializer
from .throttling import EdgeScopedRateThrottle

logger = logging.getLogger(__name__)

MAX_CSP_REPORT_BYTES = 16_384


class ReportsJSONParser(JSONParser):
    media_type = "application/reports+json"


class CspReportJSONParser(JSONParser):
    media_type = "application/csp-report"


def _sanitize_log_field(value: Any, max_len: int = 200) -> str:
    if value is None:
        return ""
    cleaned = str(value).replace("\r", " ").replace("\n", " ").strip()
    return cleaned[:max_len]


def _extract_csp_summary(payload: Any) -> list[dict[str, str]]:
    reports: list[dict[str, str]] = []
    items = payload if isinstance(payload, list) else [payload]

    for item in items[:10]:
        if not isinstance(item, dict):
            continue
        body = (
            item.get("csp-report")
            or item.get("body")
            or item
        )
        if not isinstance(body, dict):
            continue
        reports.append(
            {
                "document_uri": _sanitize_log_field(
                    body.get("document-uri") or body.get("documentURL")
                ),
                "blocked_uri": _sanitize_log_field(
                    body.get("blocked-uri") or body.get("blockedURL")
                ),
                "violated_directive": _sanitize_log_field(
                    body.get("violated-directive") or body.get("violatedDirective")
                ),
                "effective_directive": _sanitize_log_field(
                    body.get("effective-directive") or body.get("effectiveDirective")
                ),
            }
        )
    return reports


class CspReportView(APIView):
    """
    Receives browser CSP violation reports (Reporting API & legacy report-uri).
    Enforces a strict <= 16 KB raw body cap prior to JSON parsing and 30/min IP throttling.
    """

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes = [EdgeScopedRateThrottle]
    throttle_scope = "csp_report"
    parser_classes = [ReportsJSONParser, CspReportJSONParser, JSONParser]

    def _too_large_response(self) -> Response:
        return Response(
            {
                "error": {
                    "code": "validation_error",
                    "message": "CSP report payload exceeds 16 KB maximum size.",
                    "fields": {},
                }
            },
            status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        )

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        django_request = request._request
        raw_cl = django_request.META.get("CONTENT_LENGTH")
        if raw_cl not in (None, ""):
            try:
                content_length = int(raw_cl)
            except (TypeError, ValueError):
                return self._too_large_response()
            if content_length < 0 or content_length > MAX_CSP_REPORT_BYTES:
                return self._too_large_response()

        if hasattr(django_request, "_body") and django_request._body is not None:
            raw_body = django_request._body
        else:
            raw_body = django_request.read(MAX_CSP_REPORT_BYTES + 1)

        if len(raw_body) > MAX_CSP_REPORT_BYTES:
            return self._too_large_response()

        django_request._body = raw_body
        django_request._stream = io.BytesIO(raw_body)
        django_request._read_started = False

        summary = _extract_csp_summary(request.data)
        if summary:
            logger.warning("CSP violation report received: %s", summary)

        return Response(status=status.HTTP_204_NO_CONTENT)


class SiteConfigView(APIView):
    """Returns singleton StoreSettings public DTO for storefront rendering."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]

    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = SiteConfigSerializer(StoreSettings.get_solo())
        return Response(serializer.data, status=status.HTTP_200_OK)


class ContactInquiryCreateView(APIView):
    """Accepts public contact inquiries with honeypot check and 5/min IP throttling."""

    authentication_classes: list[type] = []
    permission_classes = [AllowAny]
    throttle_classes = [EdgeScopedRateThrottle]
    throttle_scope = "contact"

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        serializer = ContactInquiryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inquiry = serializer.save()
        return Response(
            {
                "id": str(inquiry.id),
                "message": "Thank you for contacting us. Your inquiry has been received.",
            },
            status=status.HTTP_201_CREATED,
        )
