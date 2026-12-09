from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.exceptions import (
    AuthenticationFailed,
    NotAuthenticated,
    NotFound,
    PermissionDenied,
    Throttled,
    ValidationError,
)
from rest_framework.views import exception_handler


def _extract_message(detail: Any, default: str) -> str:
    if isinstance(detail, dict):
        if "detail" in detail:
            return _extract_message(detail["detail"], default)
        for val in detail.values():
            return _extract_message(val, default)
        return default
    if isinstance(detail, list):
        return _extract_message(detail[0], default) if detail else default
    if detail is not None and str(detail).strip():
        return str(detail)
    return default


def _flatten_field_errors(
    data: dict[str, Any], prefix: str = ""
) -> tuple[dict[str, list[str]], str | None]:
    fields: dict[str, list[str]] = {}
    non_field_msg: str | None = None

    for key, val in data.items():
        if key in ("non_field_errors", "detail") and not prefix:
            items = [str(v) for v in (val if isinstance(val, list) else [val])]
            if items and non_field_msg is None:
                non_field_msg = items[0]
            continue

        field_key = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(val, dict):
            nested_fields, _ = _flatten_field_errors(val, prefix=field_key)
            fields.update(nested_fields)
        elif isinstance(val, list):
            fields[field_key] = [str(v) for v in val]
        else:
            fields[field_key] = [str(val)]

    return fields, non_field_msg


def custom_exception_handler(exc, context):
    """Normalizes DRF exceptions to CONTRACTS.md §3.1 standard error envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    code = "error"
    message = "Request could not be completed."
    fields: dict[str, list[str]] = {}

    if isinstance(exc, ValidationError):
        code = "validation_error"
        message = "Validation failed."
        if isinstance(response.data, dict):
            fields, non_field_msg = _flatten_field_errors(response.data)
            if non_field_msg:
                message = non_field_msg
        elif isinstance(response.data, list) and response.data:
            message = str(response.data[0])
    elif isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
        code = "authentication_failed"
        message = _extract_message(
            getattr(exc, "detail", None), "Authentication failed."
        )
    elif isinstance(exc, PermissionDenied):
        code = "permission_denied"
        message = _extract_message(getattr(exc, "detail", None), "Permission denied.")
    elif isinstance(exc, NotFound):
        code = "not_found"
        message = _extract_message(getattr(exc, "detail", None), "Resource not found.")
    elif isinstance(exc, Throttled):
        code = "throttled"
        message = _extract_message(getattr(exc, "detail", None), "Too many requests.")
    elif response.status_code == status.HTTP_409_CONFLICT:
        code = "conflict"
        message = _extract_message(response.data, "Resource state conflict.")
    elif response.status_code == status.HTTP_502_BAD_GATEWAY:
        code = "bad_gateway"
        message = _extract_message(response.data, "Upstream payment gateway error.")
    elif isinstance(response.data, dict) and "detail" in response.data:
        code = str(getattr(exc, "default_code", "error"))
        message = _extract_message(response.data["detail"], message)

    response.data = {
        "error": {
            "code": str(code),
            "message": message,
            "fields": fields,
        }
    }
    return response
