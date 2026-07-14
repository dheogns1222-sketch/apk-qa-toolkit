"""권한 diff 로직 테스트."""

from __future__ import annotations

from pathlib import Path

from apkqa.diffing import diff_permissions
from apkqa.parser import parse_xml


def test_diff_added_and_removed() -> None:
    old = ["android.permission.INTERNET", "android.permission.READ_PHONE_STATE"]
    new = ["android.permission.INTERNET", "android.permission.CAMERA"]
    result = diff_permissions(old, new)
    assert result.added == ["android.permission.CAMERA"]
    assert result.removed == ["android.permission.READ_PHONE_STATE"]
    assert result.kept == ["android.permission.INTERNET"]
    assert result.has_changes


def test_diff_no_change() -> None:
    perms = ["android.permission.INTERNET", "android.permission.VIBRATE"]
    result = diff_permissions(perms, list(reversed(perms)))
    assert not result.has_changes
    assert result.added == [] and result.removed == []
    assert result.kept == sorted(perms)


def test_diff_dangerous_added_detection() -> None:
    result = diff_permissions(
        ["android.permission.INTERNET"],
        [
            "android.permission.INTERNET",
            "android.permission.CAMERA",
            "android.permission.ACCESS_NETWORK_STATE",
        ],
    )
    # 추가 2개 중 dangerous는 CAMERA 하나만
    assert result.added_dangerous == ["android.permission.CAMERA"]


def test_diff_example_manifests_v1_to_v2(manifest_v1: Path, manifest_v2: Path) -> None:
    old = parse_xml(manifest_v1)
    new = parse_xml(manifest_v2)
    result = diff_permissions(old.permissions, new.permissions)
    assert result.added == [
        "android.permission.ACCESS_COARSE_LOCATION",
        "android.permission.ACCESS_FINE_LOCATION",
        "android.permission.CAMERA",
    ]
    assert result.removed == []
    assert len(result.added_dangerous) == 3
