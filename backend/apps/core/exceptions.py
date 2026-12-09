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
            for key, val in response.data.items():
                if key == "non_field_errors":
                    items = [str(v) for v in (val if isinstance(val, list) else [val])]
                    if items:
                        message = items[0]
                    fields[key] = items
                else:
                    fields[str(key)] = [
                        str(v) for v in (val if isinstance(val, list) else [val])
                    ]
        elif isinstance(response.data, list) and response.data:
            message = str(response.data[0])
    elif isinstance(exc, (AuthenticationFailed, NotAuthenticated)):
        code = "authentication_failed"
        message = str(getattr(exc, "detail", "Authentication failed."))
    elif isinstance(exc, PermissionDenied):
        code = "permission_denied"
        message = str(getattr(exc, "detail", "Permission denied."))
    elif isinstance(exc, NotFound):
        code = "not_found"
        message = str(getattr(exc, "detail", "Resource not found."))
    elif isinstance(exc, Throttled):
        code = "throttled"
        message = str(getattr(exc, "detail", "Too many requests."))
    elif response.status_code == status.HTTP_409_CONFLICT:
        code = "conflict"
        message = (
            str(response.data.get("detail", message))
            if isinstance(response.data, dict)
            else message
        )
    elif isinstance(response.data, dict) and "detail" in response.data:
        code = getattr(exc, "default_code", "error")
        message = str(response.data["detail"])

    response.data = {
        "error": {
            "code": str(code),
            "message": message,
            "fields": fields,
        }
    }
    return response
