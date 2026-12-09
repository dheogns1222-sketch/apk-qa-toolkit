"""텍스트 매니페스트 파싱 및 APK 분기 테스트."""

from __future__ import annotations

from pathlib import Path

import pytest

from apkqa import parser
from apkqa.parser import Component, ManifestInfo, ManifestParseError, parse_manifest, parse_xml


def test_parse_v1_app_info(manifest_v1: Path) -> None:
    info = parse_xml(manifest_v1)
    assert info.package == "com.example.pocketdungeon"
    assert info.version_name == "1.4.2"
    assert info.version_code == "10402"
    assert info.min_sdk == "24"
    assert info.target_sdk == "34"


def test_parse_v1_permissions(manifest_v1: Path) -> None:
    info = parse_xml(manifest_v1)
    assert "android.permission.INTERNET" in info.permissions
    assert "com.android.vending.BILLING" in info.permissions
    assert len(info.permissions) == 8
    # v1에는 카메라·위치 권한이 없어야 한다
    assert "android.permission.CAMERA" not in info.permissions


def test_exported_components_only_true(manifest_v1: Path) -> None:
    info = parse_xml(manifest_v1)
    names = {c.name for c in info.exported_components}
    kinds = {c.kind for c in info.exported_components}
    assert "com.example.pocketdungeon.MainActivity" in names
    assert "com.example.pocketdungeon.push.PushClickReceiver" in names
    # exported=false 인 컴포넌트는 제외
    assert "com.example.pocketdungeon.SettingsActivity" not in names
    assert "com.example.pocketdungeon.push.FcmListenerService" not in names
    assert kinds == {"activity", "receiver"}


def test_parse_duplicate_permissions_deduplicated(tmp_path: Path) -> None:
    xml = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
        ' package="com.example.x">'
        '<uses-permission android:name="android.permission.INTERNET"/>'
        '<uses-permission android:name="android.permission.INTERNET"/>'
        "</manifest>"
    )
    path = tmp_path / "AndroidManifest.xml"
    path.write_text(xml, encoding="utf-8")
    info = parse_xml(path)
    assert info.permissions == ["android.permission.INTERNET"]


def test_parse_invalid_xml_raises(tmp_path: Path) -> None:
    path = tmp_path / "broken.xml"
    path.write_text("<manifest><unclosed>", encoding="utf-8")
    with pytest.raises(ManifestParseError):
        parse_xml(path)


def test_parse_wrong_root_tag_raises(tmp_path: Path) -> None:
    path = tmp_path / "resources.xml"
    path.write_text("<resources></resources>", encoding="utf-8")
    with pytest.raises(ManifestParseError, match="루트 태그"):
        parse_xml(path)


def test_parse_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(ManifestParseError, match="존재하지"):
        parse_manifest(tmp_path / "no_such_file.xml")


def test_apk_extension_dispatches_to_apk_parser(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """.apk 확장자는 pyaxmlparser 경로로 분기한다 (바이너리 파싱은 모킹).

    실제 APK는 저장소에 커밋하지 않으므로, 분기 로직만 단위 검증한다.
    """
    fake_apk = tmp_path / "sample.apk"
    fake_apk.write_bytes(b"PK\x03\x04 not a real apk")
    sentinel = ManifestInfo(
        source=str(fake_apk),
        package="com.example.mocked",
        permissions=["android.permission.CAMERA"],
        exported_components=[Component("activity", "com.example.mocked.Main")],
    )
    called: list[Path] = []

    def fake_parse_apk(path: Path) -> ManifestInfo:
        called.append(Path(path))
        return sentinel

    monkeypatch.setattr(parser, "parse_apk", fake_parse_apk)
    info = parse_manifest(fake_apk)
    assert called == [fake_apk]
    assert info is sentinel


def test_parse_apk_corrupt_binary_raises_manifest_parse_error(tmp_path: Path) -> None:
    """오류 처리 경로(모킹 없음): 진짜 깨진 .apk(zip 형식이 아닌 바이너리)를
    실제 pyaxmlparser로 파싱하면 원본 예외가 그대로 새지 않고
    ManifestParseError로 감싸져야 한다 (위 테스트는 parse_apk 자체를 모킹해
    이 실패 경로를 가려버려서 별도로 실배선 검증한다).
    """
    corrupt_apk = tmp_path / "broken.apk"
    corrupt_apk.write_bytes(b"this is not a zip/apk file at all" * 10)
    with pytest.raises(ManifestParseError, match="APK 파싱 실패"):
        parser.parse_apk(corrupt_apk)


def test_parse_manifest_dispatches_corrupt_apk_end_to_end(tmp_path: Path) -> None:
    """오류 처리 경로: 확장자 분기(parse_manifest)를 거쳐도 깨진 APK는
    동일하게 ManifestParseError로 실패해야 한다 (실배선, 모킹 없음)."""
    corrupt_apk = tmp_path / "broken.apk"
    corrupt_apk.write_bytes(b"\x00\x01\x02garbage-not-a-zip")
    with pytest.raises(ManifestParseError):
        parse_manifest(corrupt_apk)
