from __future__ import annotations

import logging
from typing import Any

from rest_framework import status
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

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

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        if len(request.body) > MAX_CSP_REPORT_BYTES:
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

        summary = _extract_csp_summary(request.data)
        if summary:
            logger.warning("CSP violation report received: %s", summary)

        return Response(status=status.HTTP_204_NO_CONTENT)
