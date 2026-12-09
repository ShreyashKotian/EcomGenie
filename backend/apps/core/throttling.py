from axes.helpers import get_client_ip_address
from rest_framework.settings import api_settings
from rest_framework.throttling import ScopedRateThrottle


class EdgeScopedRateThrottle(ScopedRateThrottle):
    """
    100% client-IP parity with django-axes/ipware.
    Never falls back to spoofable raw HTTP_X_FORWARDED_FOR when NUM_PROXIES is None.
    """

    def get_ident(self, request):
        if api_settings.NUM_PROXIES is not None:
            return super().get_ident(request)
        django_request = getattr(request, "_request", request)
        return (
            get_client_ip_address(django_request)
            or django_request.META.get("REMOTE_ADDR")
            or None
        )
