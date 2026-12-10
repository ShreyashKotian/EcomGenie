from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.admin import SavedAddressInline, UserAdmin
from apps.accounts.models import SavedAddress

User = get_user_model()

EXPECTED_ADDRESS_FIELDS = {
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
}


def _create_user(suffix: str):
    return User.objects.create_user(
        username=f"addr_api_{suffix}",
        email=f"addr_api_{suffix}@example.com",
        password="V3ryStr0ng!Password2026",
    )


def _auth_client(user) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _address_payload(**overrides):
    data = {
        "full_name": "Aarav Sharma",
        "line1": "42 MG Road",
        "line2": "Suite 3B",
        "city": "Bengaluru",
        "state": "Karnataka",
        "postal_code": "560001",
        "country": "India",
        "phone": "+919876543210",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestSavedAddressesAPI:
    def test_anonymous_requests_return_401(self):
        client = APIClient()
        random_id = uuid.uuid4()

        for method, path, body in (
            ("get", "/api/auth/addresses/", None),
            ("post", "/api/auth/addresses/", _address_payload()),
            ("patch", f"/api/auth/addresses/{random_id}/", {"city": "Mumbai"}),
            ("delete", f"/api/auth/addresses/{random_id}/", None),
        ):
            resp = getattr(client, method)(path, body, format="json")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED
            assert resp.json()["error"]["code"] == "authentication_failed"

    def test_create_first_address_auto_defaults_and_normalizes_whitespace(self):
        user = _create_user("first")
        client = _auth_client(user)

        resp = client.post(
            "/api/auth/addresses/",
            _address_payload(
                label="   ",
                full_name="  Aarav Sharma  ",
                line1="  42 MG Road  ",
                line2="   ",
                city="  Bengaluru ",
                state=" Karnataka ",
                postal_code=" 560001 ",
                country="   ",
                phone=" +919876543210 ",
                is_default=False,
            ),
            format="json",
        )

        assert resp.status_code == status.HTTP_201_CREATED
        data = resp.json()
        assert set(data.keys()) == EXPECTED_ADDRESS_FIELDS
        assert data["label"] == "Home"
        assert data["full_name"] == "Aarav Sharma"
        assert data["line1"] == "42 MG Road"
        assert data["line2"] == ""
        assert data["city"] == "Bengaluru"
        assert data["state"] == "Karnataka"
        assert data["postal_code"] == "560001"
        assert data["country"] == "India"
        assert data["phone"] == "+919876543210"
        assert data["is_default"] is True

    def test_blank_required_fields_rejected_with_400(self):
        user = _create_user("blank")
        client = _auth_client(user)

        resp = client.post(
            "/api/auth/addresses/",
            _address_payload(full_name="   ", line1="   "),
            format="json",
        )

        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        err = resp.json()["error"]
        assert err["code"] == "validation_error"
        assert "full_name" in err["fields"]
        assert "line1" in err["fields"]

    def test_create_second_address_with_default_true_atomically_demotes_first(self):
        user = _create_user("demote")
        client = _auth_client(user)

        first = client.post(
            "/api/auth/addresses/",
            _address_payload(label="Home"),
            format="json",
        )
        assert first.status_code == status.HTTP_201_CREATED
        first_id = first.json()["id"]

        second = client.post(
            "/api/auth/addresses/",
            _address_payload(label="Office", city="Mumbai", is_default=True),
            format="json",
        )
        assert second.status_code == status.HTTP_201_CREATED
        second_data = second.json()
        assert second_data["is_default"] is True

        assert SavedAddress.objects.get(pk=first_id).is_default is False
        assert SavedAddress.objects.get(pk=second_data["id"]).is_default is True

        list_resp = client.get("/api/auth/addresses/")
        assert list_resp.status_code == status.HTTP_200_OK
        items = list_resp.json()
        assert isinstance(items, list)
        assert [item["id"] for item in items] == [second_data["id"], first_id]

    def test_patch_partial_update_and_default_toggle(self):
        user = _create_user("patch")
        client = _auth_client(user)

        addr1 = client.post(
            "/api/auth/addresses/",
            _address_payload(label="Home"),
            format="json",
        ).json()
        addr2 = client.post(
            "/api/auth/addresses/",
            _address_payload(label="Office", city="Pune", is_default=False),
            format="json",
        ).json()

        # Partial update without is_default preserves default flag
        partial_resp = client.patch(
            f"/api/auth/addresses/{addr1['id']}/",
            {"line2": "  Floor 4  "},
            format="json",
        )
        assert partial_resp.status_code == status.HTTP_200_OK
        assert partial_resp.json()["line2"] == "Floor 4"
        assert partial_resp.json()["is_default"] is True

        # Toggle default to addr2
        toggle_resp = client.patch(
            f"/api/auth/addresses/{addr2['id']}/",
            {"is_default": True, "city": " Hyderabad "},
            format="json",
        )
        assert toggle_resp.status_code == status.HTTP_200_OK
        toggled = toggle_resp.json()
        assert toggled["is_default"] is True
        assert toggled["city"] == "Hyderabad"

        assert SavedAddress.objects.get(pk=addr1["id"]).is_default is False
        assert SavedAddress.objects.get(pk=addr2["id"]).is_default is True

    def test_delete_default_address_promotes_most_recently_updated_remaining(self):
        user = _create_user("delete")
        client = _auth_client(user)

        default_addr = SavedAddress.objects.create(
            user=user, **_address_payload(label="Home", is_default=True)
        )
        older = SavedAddress.objects.create(
            user=user, **_address_payload(label="Parents", city="Jaipur", is_default=False)
        )
        newer = SavedAddress.objects.create(
            user=user, **_address_payload(label="Office", city="Delhi", is_default=False)
        )

        now = timezone.now()
        SavedAddress.objects.filter(pk=older.pk).update(
            updated_at=now - timedelta(days=2)
        )
        SavedAddress.objects.filter(pk=newer.pk).update(
            updated_at=now - timedelta(hours=1)
        )

        del_resp = client.delete(f"/api/auth/addresses/{default_addr.id}/")
        assert del_resp.status_code == status.HTTP_204_NO_CONTENT
        assert not SavedAddress.objects.filter(pk=default_addr.id).exists()

        newer.refresh_from_db()
        older.refresh_from_db()
        assert newer.is_default is True
        assert older.is_default is False

    def test_max_20_saved_addresses_enforced(self):
        user = _create_user("max20")
        client = _auth_client(user)

        SavedAddress.objects.bulk_create(
            [
                SavedAddress(
                    user=user,
                    **_address_payload(
                        label=f"Addr {i}",
                        is_default=(i == 0),
                    ),
                )
                for i in range(20)
            ]
        )

        resp = client.post(
            "/api/auth/addresses/",
            _address_payload(label="21st"),
            format="json",
        )
        assert resp.status_code == status.HTTP_400_BAD_REQUEST
        assert resp.json()["error"]["code"] == "validation_error"
        assert SavedAddress.objects.filter(user=user).count() == 20

    def test_cross_user_idor_returns_404_and_empty_list(self):
        owner = _create_user("owner")
        attacker = _create_user("attacker")

        owner_addr = SavedAddress.objects.create(
            user=owner, **_address_payload(is_default=True)
        )

        attacker_client = _auth_client(attacker)

        get_resp = attacker_client.get("/api/auth/addresses/")
        assert get_resp.status_code == status.HTTP_200_OK
        assert get_resp.json() == []

        patch_resp = attacker_client.patch(
            f"/api/auth/addresses/{owner_addr.id}/",
            {"full_name": "Attacker"},
            format="json",
        )
        assert patch_resp.status_code == status.HTTP_404_NOT_FOUND
        assert patch_resp.json()["error"]["code"] == "not_found"

        delete_resp = attacker_client.delete(
            f"/api/auth/addresses/{owner_addr.id}/"
        )
        assert delete_resp.status_code == status.HTTP_404_NOT_FOUND
        assert delete_resp.json()["error"]["code"] == "not_found"

        owner_addr.refresh_from_db()
        assert owner_addr.full_name == "Aarav Sharma"

    def test_user_admin_includes_saved_address_inline(self):
        assert SavedAddressInline in UserAdmin.inlines
        assert SavedAddressInline.tab is True
        assert SavedAddressInline.extra == 0
