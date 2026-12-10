from __future__ import annotations

from typing import Any

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from rest_framework import serializers

from .models import SavedAddress

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializes UserDTO strictly per CONTRACTS.md §5.1."""

    class Meta:
        model = User
        fields = ("id", "email", "username", "phone", "is_staff")
        read_only_fields = ("id", "email", "username", "phone", "is_staff")


class RegisterSerializer(serializers.Serializer):
    """Validates new customer registration with Argon2 hashing and Django password validators."""

    email = serializers.EmailField(max_length=254)
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )
    phone = serializers.CharField(
        max_length=20,
        required=False,
        allow_blank=True,
        default="",
    )

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError("User with this email already exists.")
        return normalized

    def validate_username(self, value: str) -> str:
        cleaned = value.strip()
        User.username_validator(cleaned)
        if User.objects.filter(username=cleaned).exists():
            raise serializers.ValidationError("A user with that username already exists.")
        return cleaned

    def validate_phone(self, value: str) -> str:
        return value.strip()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        candidate = User(
            email=attrs["email"],
            username=attrs["username"],
            phone=attrs.get("phone", ""),
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs

    def create(self, validated_data: dict[str, Any]):
        try:
            return User.objects.create_user(
                email=validated_data["email"],
                username=validated_data["username"],
                password=validated_data["password"],
                phone=validated_data.get("phone", ""),
            )
        except IntegrityError as exc:
            raise serializers.ValidationError(
                {"email": ["User with this email or username already exists."]}
            ) from exc


class SavedAddressSerializer(serializers.ModelSerializer):
    """Validates and serializes SavedAddressDTO per CONTRACTS.md §5.6."""

    label = serializers.CharField(
        max_length=40,
        required=False,
        allow_blank=True,
        default="Home",
        trim_whitespace=True,
    )
    full_name = serializers.CharField(
        max_length=120, required=True, allow_blank=False, trim_whitespace=True
    )
    line1 = serializers.CharField(
        max_length=255, required=True, allow_blank=False, trim_whitespace=True
    )
    line2 = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
        default="",
        trim_whitespace=True,
    )
    city = serializers.CharField(
        max_length=120, required=True, allow_blank=False, trim_whitespace=True
    )
    state = serializers.CharField(
        max_length=120, required=True, allow_blank=False, trim_whitespace=True
    )
    postal_code = serializers.CharField(
        max_length=32, required=True, allow_blank=False, trim_whitespace=True
    )
    country = serializers.CharField(
        max_length=64,
        required=False,
        allow_blank=True,
        default="India",
        trim_whitespace=True,
    )
    phone = serializers.CharField(
        max_length=32, required=True, allow_blank=False, trim_whitespace=True
    )
    is_default = serializers.BooleanField(required=False, default=False)

    class Meta:
        model = SavedAddress
        fields = (
            "id",
            "label",
            "full_name",
            "line1",
            "line2",
            "city",
            "state",
            "postal_code",
            "country",
            "phone",
            "is_default",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_label(self, value: str) -> str:
        cleaned = value.strip()
        return cleaned or "Home"

    def validate_country(self, value: str) -> str:
        cleaned = value.strip()
        return cleaned or "India"

    def validate_line2(self, value: str) -> str:
        return value.strip()

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        for field in (
            "full_name",
            "line1",
            "city",
            "state",
            "postal_code",
            "country",
            "phone",
        ):
            if field in attrs:
                cleaned = attrs[field].strip()
                if not cleaned:
                    raise serializers.ValidationError(
                        {field: ["This field may not be blank."]}
                    )
                attrs[field] = cleaned
        return attrs
