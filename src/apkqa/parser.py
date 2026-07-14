"""APK 및 텍스트 AndroidManifest.xml 파서.

- ``.apk`` 파일: pyaxmlparser로 바이너리 AXML을 파싱한다.
  (구 워크플로우의 AXMLPrinter2.jar + bat 파일을 대체하는 부분)
- ``.xml`` 등 텍스트 매니페스트: 표준 라이브러리 ElementTree로 파싱한다.

두 경로 모두 동일한 :class:`ManifestInfo` 를 반환하므로,
리포트·diff 로직은 입력이 APK였는지 텍스트였는지 신경 쓰지 않는다.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

ANDROID_NS = "http://schemas.android.com/apk/res/android"
_COMPONENT_KINDS = ("activity", "activity-alias", "service", "receiver", "provider")


class ManifestParseError(Exception):
    """매니페스트를 읽거나 해석할 수 없을 때 발생."""


@dataclass(frozen=True)
class Component:
    """exported 컴포넌트 하나 (외부 앱이 호출 가능한 진입점)."""

    kind: str
    name: str


@dataclass
class ManifestInfo:
    """매니페스트에서 추출한 감사 대상 정보."""

    source: str = ""
    package: str = ""
    version_name: str = ""
    version_code: str = ""
    min_sdk: str = ""
    target_sdk: str = ""
    permissions: list[str] = field(default_factory=list)
    exported_components: list[Component] = field(default_factory=list)


def _android_attr(element: ET.Element, attr: str) -> str:
    """android: 네임스페이스 속성을 문자열로 읽는다."""
    value = element.get(f"{{{ANDROID_NS}}}{attr}")
    return "" if value is None else str(value)


def _local_tag(tag: object) -> str:
    """네임스페이스가 붙은 태그명에서 로컬 이름만 취한다."""
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[-1]


def _extract(root: ET.Element, source: str) -> ManifestInfo:
    """<manifest> 루트 엘리먼트에서 감사 정보를 추출한다.

    표준 ElementTree와 lxml(pyaxmlparser가 반환) 양쪽에서 동작하도록
    공통 API(get / iter)만 사용한다.
    """
    info = ManifestInfo(
        source=source,
        package=str(root.get("package") or ""),
        version_name=_android_attr(root, "versionName"),
        version_code=str(root.get(f"{{{ANDROID_NS}}}versionCode") or ""),
    )

    seen: set[str] = set()
    for element in root.iter():
        tag = _local_tag(element.tag)
        if tag == "uses-sdk":
            info.min_sdk = _android_attr(element, "minSdkVersion") or info.min_sdk
            info.target_sdk = _android_attr(element, "targetSdkVersion") or info.target_sdk
        elif tag == "uses-permission":
            name = _android_attr(element, "name")
            if name and name not in seen:
                seen.add(name)
                info.permissions.append(name)
        elif tag in _COMPONENT_KINDS and _android_attr(element, "exported") == "true":
            name = _android_attr(element, "name")
            if name:
                info.exported_components.append(Component(kind=tag, name=name))
    return info


def parse_xml(path: str | Path) -> ManifestInfo:
    """텍스트(디코딩된) AndroidManifest.xml을 파싱한다."""
    path = Path(path)
    try:
        tree = ET.parse(path)
    except ET.ParseError as exc:
        raise ManifestParseError(f"XML 해석 실패: {path} ({exc})") from exc
    except OSError as exc:
        raise ManifestParseError(f"파일을 열 수 없습니다: {path} ({exc})") from exc

    root = tree.getroot()
    if _local_tag(root.tag) != "manifest":
        raise ManifestParseError(
            f"AndroidManifest 형식이 아닙니다 (루트 태그: <{_local_tag(root.tag)}>): {path}"
        )
    return _extract(root, source=path.as_posix())


def parse_apk(path: str | Path) -> ManifestInfo:
    """APK 바이너리에서 매니페스트를 파싱한다 (pyaxmlparser)."""
    path = Path(path)
    try:
        from pyaxmlparser import APK
    except ImportError as exc:  # pragma: no cover - 의존성 설치 문제
        raise ManifestParseError(
            "APK 파싱에는 pyaxmlparser가 필요합니다: pip install pyaxmlparser"
        ) from exc

    try:
        apk = APK(str(path))
        root = apk.get_android_manifest_xml()
    except Exception as exc:
        raise ManifestParseError(f"APK 파싱 실패: {path} ({exc})") from exc
    if root is None:
        raise ManifestParseError(f"APK에서 AndroidManifest.xml을 찾지 못했습니다: {path}")

    info = _extract(root, source=path.as_posix())
    # 바이너리 AXML에서 리소스 참조로 남는 값은 pyaxmlparser 해석 결과로 보강한다.
    info.package = info.package or str(apk.get_package() or "")
    info.version_name = info.version_name or str(apk.version_name or "")
    info.version_code = info.version_code or str(apk.version_code or "")
    if not info.permissions:
        info.permissions = [str(p) for p in apk.get_permissions() or []]
    return info


def parse_manifest(path: str | Path) -> ManifestInfo:
    """확장자에 따라 APK/텍스트 매니페스트 파싱을 자동 분기한다."""
    path = Path(path)
    if not path.is_file():
        raise ManifestParseError(f"파일이 존재하지 않습니다: {path}")
    if path.suffix.lower() == ".apk":
        return parse_apk(path)
    return parse_xml(path)
