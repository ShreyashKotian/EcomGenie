import uuid
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.accounts.models import SavedAddress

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


@pytest.mark.django_db
class TestSavedAddressModel:
    """Verify SavedAddress defaults, ordering, and single-default-per-user DB constraint."""

    def _create_user(self, suffix: str):
        return User.objects.create_user(
            username=f"addruser{suffix}",
            email=f"addruser{suffix}@example.com",
            password="Str0ng!Password#1",
        )

    def _create_address(self, user, **overrides):
        defaults = {
            "full_name": "Aarav Sharma",
            "line1": "42 MG Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "postal_code": "560001",
            "phone": "+919876543210",
        }
        defaults.update(overrides)
        return SavedAddress.objects.create(user=user, **defaults)

    def test_saved_address_creation_and_defaults(self):
        user = self._create_user("create")
        addr = self._create_address(user)
        assert isinstance(addr.id, uuid.UUID)
        assert SavedAddress._meta.get_field("id").editable is False
        assert addr.label == "Home"
        assert addr.line2 == ""
        assert addr.country == "India"
        assert addr.is_default is False
        assert addr.created_at is not None
        assert addr.updated_at is not None
        assert list(user.saved_addresses.all()) == [addr]

    def test_saved_address_ordering_default_first_then_most_recently_updated(self):
        user = self._create_user("order")
        now = timezone.now()

        oldest_default = self._create_address(
            user, label="Home", is_default=True
        )
        middle_non_default = self._create_address(
            user, label="Parents", is_default=False
        )
        newest_non_default = self._create_address(
            user, label="Office", is_default=False
        )

        SavedAddress.objects.filter(pk=oldest_default.pk).update(
            updated_at=now - timedelta(days=2)
        )
        SavedAddress.objects.filter(pk=middle_non_default.pk).update(
            updated_at=now - timedelta(days=1)
        )
        SavedAddress.objects.filter(pk=newest_non_default.pk).update(
            updated_at=now
        )

        ordered_ids = list(
            SavedAddress.objects.filter(user=user).values_list("id", flat=True)
        )
        assert ordered_ids == [
            oldest_default.id,
            newest_non_default.id,
            middle_non_default.id,
        ]

    def test_single_default_address_per_user_constraint(self):
        user1 = self._create_user("uniq1")
        user2 = self._create_user("uniq2")

        self._create_address(user1, label="Home", is_default=True)
        # Another user can still have their own default address
        other_default = self._create_address(user2, label="Home", is_default=True)
        assert other_default.is_default is True

        # Second default for same user violates partial unique constraint
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                self._create_address(user1, label="Office", is_default=True)

    def test_multiple_non_default_addresses_allowed_for_same_user(self):
        user = self._create_user("multifalse")
        a1 = self._create_address(user, label="Office", is_default=False)
        a2 = self._create_address(user, label="Gym", is_default=False)
        a3 = self._create_address(user, label="Parents", is_default=False)

        assert user.saved_addresses.count() == 3
        assert {a1.id, a2.id, a3.id} == set(
            user.saved_addresses.values_list("id", flat=True)
        )
