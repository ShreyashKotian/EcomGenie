import uuid

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    """Verify User UUID PK, unique email, auth fields, and Argon2 password hashing."""

    def test_user_uses_uuid_primary_key(self):
        user = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="Str0ng!Password#1",
        )
        assert isinstance(user.id, uuid.UUID)
        assert user.pk == user.id
        pk_field = User._meta.get_field("id")
        assert pk_field.primary_key is True
        assert pk_field.editable is False

    def test_user_email_is_username_field_and_unique(self):
        assert User.USERNAME_FIELD == "email"
        assert User.REQUIRED_FIELDS == ["username"]

        User.objects.create_user(
            username="bob1",
            email="bob@example.com",
            password="Str0ng!Password#2",
        )
        with pytest.raises(IntegrityError):
            User.objects.create_user(
                username="bob2",
                email="bob@example.com",
                password="Str0ng!Password#3",
            )

    def test_user_password_hashed_with_argon2(self):
        raw_password = "Str0ng!Password#4"
        user = User.objects.create_user(
            username="charlie",
            email="charlie@example.com",
            password=raw_password,
        )
        assert user.password.startswith("argon2")
        assert user.check_password(raw_password) is True
        assert user.check_password("wrong-password") is False

    def test_user_phone_optional_and_persisted(self):
        user_blank = User.objects.create_user(
            username="dana",
            email="dana@example.com",
            password="Str0ng!Password#5",
        )
        assert user_blank.phone == ""

        user_with_phone = User.objects.create_user(
            username="eli",
            email="eli@example.com",
            password="Str0ng!Password#6",
            phone="+919876543210",
        )
        user_with_phone.refresh_from_db()
        assert user_with_phone.phone == "+919876543210"
