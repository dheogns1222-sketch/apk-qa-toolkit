"""apkqa 명령행 인터페이스.

- ``apkqa audit <file.apk|AndroidManifest.xml> --out report.xlsx``
- ``apkqa diff <old> <new> [--fail-on-dangerous]``
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from apkqa import __version__, catalog
from apkqa.diffing import diff_permissions
from apkqa.parser import ManifestInfo, ManifestParseError, parse_manifest
from apkqa.report import build_report, judgement_for


def _configure_stdout() -> None:
    """Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않도록 보정한다."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(errors="replace")


def _print_audit_summary(info: ManifestInfo, out_path: str) -> None:
    dangerous = [p for p in info.permissions if catalog.is_dangerous(p)]
    print(f"[apkqa] 대상        : {info.source}")
    print(f"[apkqa] 패키지      : {info.package or '-'}")
    print(
        f"[apkqa] 버전        : {info.version_name or '-'} (code {info.version_code or '-'})"
    )
    print(f"[apkqa] SDK         : min {info.min_sdk or '-'} / target {info.target_sdk or '-'}")
    print(f"[apkqa] 권한        : 총 {len(info.permissions)}개 (dangerous {len(dangerous)}개)")
    print(f"[apkqa] exported    : {len(info.exported_components)}개 컴포넌트")
    for permission in dangerous:
        print(f"         ! {permission}")
    print(f"[apkqa] 리포트 저장 : {out_path}")


def _cmd_audit(args: argparse.Namespace) -> int:
    info = parse_manifest(args.target)
    out = build_report(info, args.out)
    _print_audit_summary(info, str(out))
    return 0


def _diff_row(marker: str, permission: str) -> str:
    entry = catalog.lookup(permission)
    level = entry.protection_level if entry else catalog.UNKNOWN
    purpose = entry.purpose if entry else "-"
    return f" {marker} {permission:<52} {level:<10} {purpose}"


def _cmd_diff(args: argparse.Namespace) -> int:
    old_info = parse_manifest(args.old)
    new_info = parse_manifest(args.new)
    result = diff_permissions(old_info.permissions, new_info.permissions)

    old_label = f"{old_info.package or args.old} {old_info.version_name}".strip()
    new_label = f"{new_info.package or args.new} {new_info.version_name}".strip()
    print(f"[apkqa] 권한 diff: {old_label}  ->  {new_label}")
    print("-" * 100)

    if not result.has_changes:
        print(" 권한 변경 없음")
    for permission in result.added:
        print(_diff_row("[+]", permission))
    for permission in result.removed:
        print(_diff_row("[-]", permission))
    print("-" * 100)
    print(
        f" 추가 {len(result.added)} / 삭제 {len(result.removed)} / 유지 {len(result.kept)}"
    )

    if result.added_dangerous:
        print()
        print(f" 경고: dangerous 권한 {len(result.added_dangerous)}개 추가됨 — QA 확인 포인트:")
        for permission in result.added_dangerous:
            entry = catalog.lookup(permission)
            checkpoint = entry.qa_checkpoint if entry else "-"
            print(f"   ! {permission} [{judgement_for(catalog.DANGEROUS)}]")
            print(f"     {checkpoint}")
        if args.fail_on_dangerous:
            return 1
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="apkqa",
        description="APK/AndroidManifest 권한 감사 자동화 — 추출·분류·xlsx 리포트·버전 간 diff",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit = subparsers.add_parser(
        "audit", help="권한을 추출·분류하고 xlsx 감사 리포트를 생성"
    )
    audit.add_argument("target", help="APK 파일 또는 텍스트 AndroidManifest.xml")
    audit.add_argument(
        "--out", default="report.xlsx", help="출력 xlsx 경로 (기본: report.xlsx)"
    )
    audit.set_defaults(func=_cmd_audit)

    diff = subparsers.add_parser(
        "diff", help="두 매니페스트/APK 간 권한 추가·삭제 비교 (업데이트 QA)"
    )
    diff.add_argument("old", help="이전 버전 APK 또는 매니페스트")
    diff.add_argument("new", help="신규 버전 APK 또는 매니페스트")
    diff.add_argument(
        "--fail-on-dangerous",
        action="store_true",
        help="dangerous 권한이 추가되면 종료 코드 1 반환 (CI 게이트용)",
    )
    diff.set_defaults(func=_cmd_diff)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_stdout()
    args = build_arg_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ManifestParseError as exc:
        print(f"[apkqa] 오류: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
