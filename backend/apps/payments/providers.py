from __future__ import annotations

import hashlib
import hmac
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import TYPE_CHECKING, Any

import razorpay
from django.conf import settings

from .models import Payment

if TYPE_CHECKING:
    from apps.orders.models import Order


class PaymentGatewayError(Exception):
    """Raised when an upstream payment gateway call fails or returns invalid data."""


class WebhookVerificationError(Exception):
    """Raised when a payment webhook signature or payload fails verification."""


def to_minor_units(amount: Decimal) -> int:
    """Convert a major-unit Decimal amount to integer minor units (paise/cents)."""
    return int((amount * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class PaymentSessionData:
    """Provider-normalized checkout session payload returned to the client."""

    provider: str
    provider_order_id: str
    amount_minor: int
    currency: str
    razorpay_key_id: str | None = None
    client_secret: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "provider": self.provider,
            "provider_order_id": self.provider_order_id,
            "amount_minor": self.amount_minor,
            "currency": self.currency,
        }
        if self.razorpay_key_id is not None:
            payload["razorpay_key_id"] = self.razorpay_key_id
        if self.client_secret is not None:
            payload["client_secret"] = self.client_secret
        return payload


class PaymentProvider(ABC):
    """Gateway adapter interface invoked strictly outside PostgreSQL row locks."""

    provider_name: str

    @abstractmethod
    def create_payment_session(self, order: Order) -> PaymentSessionData:
        """Create an upstream payment order/intent for a committed PENDING Order."""

    @abstractmethod
    def verify_webhook(self, raw_body: bytes, signature: str) -> dict[str, Any]:
        """Verify raw webhook bytes cryptographically and return parsed JSON dict."""

    @abstractmethod
    def refund_payment(
        self, provider_payment_id: str, amount_minor: int | None = None
    ) -> dict[str, Any]:
        """Issue an upstream refund for a captured payment."""

    @abstractmethod
    def fetch_order_or_payments(self, provider_order_id: str) -> dict[str, Any]:
        """Fetch upstream order/payment status for TTL reconciliation."""


class RazorpayProvider(PaymentProvider):
    """Razorpay INR primary MVP payment gateway adapter."""

    provider_name = Payment.Provider.RAZORPAY

    def _get_client(self) -> razorpay.Client:
        return razorpay.Client(
            auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
        )

    def create_payment_session(self, order: Order) -> PaymentSessionData:
        amount_minor = to_minor_units(order.total_amount)
        currency = order.currency.upper()
        client = self._get_client()
        try:
            rzp_order = client.order.create(
                {
                    "amount": amount_minor,
                    "currency": currency,
                    "receipt": order.order_number,
                    "payment_capture": 1,
                    "notes": {"order_id": str(order.id)},
                }
            )
        except Exception as exc:
            raise PaymentGatewayError(
                f"Razorpay order creation failed: {exc}"
            ) from exc

        if not isinstance(rzp_order, dict) or not rzp_order.get("id"):
            raise PaymentGatewayError(
                "Razorpay order creation returned an invalid response."
            )

        return PaymentSessionData(
            provider=self.provider_name,
            provider_order_id=str(rzp_order["id"]),
            amount_minor=amount_minor,
            currency=currency,
            razorpay_key_id=settings.RAZORPAY_KEY_ID,
        )

    def verify_webhook(self, raw_body: bytes, signature: str) -> dict[str, Any]:
        secret = (settings.RAZORPAY_WEBHOOK_SECRET or "").strip()
        if not secret or not signature or not isinstance(raw_body, (bytes, bytearray)):
            raise WebhookVerificationError("Missing webhook signature or secret.")

        try:
            raw_text = bytes(raw_body).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise WebhookVerificationError(
                "Webhook body must be valid UTF-8."
            ) from exc

        expected_signature = hmac.new(
            key=secret.encode("utf-8"),
            msg=raw_text.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_signature, signature.strip()):
            raise WebhookVerificationError("Invalid Razorpay webhook signature.")

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise WebhookVerificationError("Invalid JSON webhook payload.") from exc

        if not isinstance(payload, dict):
            raise WebhookVerificationError("Webhook payload must be a JSON object.")

        return payload

    def refund_payment(
        self, provider_payment_id: str, amount_minor: int | None = None
    ) -> dict[str, Any]:
        if not provider_payment_id:
            raise PaymentGatewayError("Missing provider_payment_id for refund.")

        client = self._get_client()
        data: dict[str, Any] = (
            {"amount": amount_minor} if amount_minor is not None else {}
        )
        try:
            result = client.payment.refund(provider_payment_id, data)
        except Exception as exc:
            raise PaymentGatewayError(f"Razorpay refund failed: {exc}") from exc

        return result if isinstance(result, dict) else {"result": result}

    def fetch_order_or_payments(self, provider_order_id: str) -> dict[str, Any]:
        client = self._get_client()
        try:
            order_data = client.order.fetch(provider_order_id)
            payments_data = client.order.payments(provider_order_id)
        except Exception as exc:
            raise PaymentGatewayError(
                f"Razorpay order/payments fetch failed: {exc}"
            ) from exc

        return {
            "order": order_data if isinstance(order_data, dict) else {},
            "payments": payments_data if isinstance(payments_data, dict) else {},
        }


class StripeProvider(PaymentProvider):
    """Post-MVP multi-currency Stripe adapter slot."""

    provider_name = Payment.Provider.STRIPE

    def create_payment_session(self, order: Order) -> PaymentSessionData:
        raise NotImplementedError(
            "StripeProvider is reserved for post-MVP multi-currency rollout."
        )

    def verify_webhook(self, raw_body: bytes, signature: str) -> dict[str, Any]:
        raise NotImplementedError(
            "StripeProvider is reserved for post-MVP multi-currency rollout."
        )

    def refund_payment(
        self, provider_payment_id: str, amount_minor: int | None = None
    ) -> dict[str, Any]:
        raise NotImplementedError(
            "StripeProvider is reserved for post-MVP multi-currency rollout."
        )

    def fetch_order_or_payments(self, provider_order_id: str) -> dict[str, Any]:
        raise NotImplementedError(
            "StripeProvider is reserved for post-MVP multi-currency rollout."
        )


def get_payment_provider(provider_name: str | None = None) -> PaymentProvider:
    """Resolve the active configured PaymentProvider adapter."""
    name = (
        (provider_name or settings.PAYMENT_PROVIDER or Payment.Provider.RAZORPAY)
        .strip()
        .upper()
    )
    if name == Payment.Provider.RAZORPAY:
        return RazorpayProvider()
    if name == Payment.Provider.STRIPE:
        return StripeProvider()
    raise PaymentGatewayError(f"Unsupported payment provider: {name}")
