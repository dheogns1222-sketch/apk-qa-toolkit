"""권한 카탈로그 조회·분류 테스트."""

from __future__ import annotations

from apkqa import catalog


def test_lookup_full_name() -> None:
    info = catalog.lookup("android.permission.CAMERA")
    assert info is not None
    assert info.protection_level == catalog.DANGEROUS
    assert info.purpose
    assert info.qa_checkpoint


def test_lookup_short_name_normalized() -> None:
    assert catalog.normalize("CAMERA") == "android.permission.CAMERA"
    info = catalog.lookup("CAMERA")
    assert info is not None
    assert info.name == "android.permission.CAMERA"


def test_lookup_vendor_prefixed_name() -> None:
    info = catalog.lookup("com.android.vending.BILLING")
    assert info is not None
    assert info.protection_level == catalog.NORMAL


def test_unknown_permission_returns_none() -> None:
    assert catalog.lookup("com.example.custom.TOTALLY_UNKNOWN") is None
    assert catalog.classify("com.example.custom.TOTALLY_UNKNOWN") == catalog.UNKNOWN


def test_dangerous_classification() -> None:
    assert catalog.is_dangerous("android.permission.ACCESS_FINE_LOCATION")
    assert catalog.is_dangerous("android.permission.READ_CONTACTS")
    assert not catalog.is_dangerous("android.permission.INTERNET")
    assert not catalog.is_dangerous("com.example.custom.TOTALLY_UNKNOWN")


def test_catalog_has_at_least_30_dangerous_entries() -> None:
    assert len(catalog.dangerous_permissions()) >= 30


def test_every_entry_has_korean_qa_checkpoint() -> None:
    for entry in catalog.CATALOG.values():
        assert entry.purpose.strip(), entry.name
        assert entry.qa_checkpoint.strip(), entry.name
        assert entry.protection_level in (catalog.DANGEROUS, catalog.NORMAL, catalog.SIGNATURE)
