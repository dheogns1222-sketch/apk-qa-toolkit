"""xlsx 리포트 생성 후 재열기 검증."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from apkqa.parser import parse_xml
from apkqa.report import AUDIT_HEADERS, AUDIT_SHEET, INFO_SHEET, build_report, judgement_for


def test_report_reopens_with_expected_sheets(manifest_v2: Path, tmp_path: Path) -> None:
    out = build_report(parse_xml(manifest_v2), tmp_path / "report.xlsx")
    assert out.is_file()
    workbook = load_workbook(out)
    assert workbook.sheetnames == [AUDIT_SHEET, INFO_SHEET]


def test_audit_sheet_headers_and_rows(manifest_v2: Path, tmp_path: Path) -> None:
    info = parse_xml(manifest_v2)
    out = build_report(info, tmp_path / "report.xlsx")
    ws = load_workbook(out)[AUDIT_SHEET]

    headers = tuple(cell.value for cell in ws[1])
    assert headers == AUDIT_HEADERS
    assert ws.freeze_panes == "A2"
    # 헤더 1행 + 권한 개수만큼 데이터 행
    assert ws.max_row == len(info.permissions) + 1

    rows = {row[1]: row for row in ws.iter_rows(min_row=2, values_only=True)}
    camera = rows["android.permission.CAMERA"]
    assert camera[2] == "dangerous"
    assert camera[5] == judgement_for("dangerous")
    internet = rows["android.permission.INTERNET"]
    assert internet[2] == "normal"
    assert internet[5] == judgement_for("normal")


def test_audit_sheet_has_dangerous_conditional_formatting(
    manifest_v2: Path, tmp_path: Path
) -> None:
    out = build_report(parse_xml(manifest_v2), tmp_path / "report.xlsx")
    ws = load_workbook(out)[AUDIT_SHEET]
    formulas = [
        rule.formula
        for fmt in ws.conditional_formatting
        for rule in fmt.rules
    ]
    assert ['$C2="dangerous"'] in formulas


def test_app_info_sheet_contents(manifest_v2: Path, tmp_path: Path) -> None:
    out = build_report(parse_xml(manifest_v2), tmp_path / "report.xlsx")
    ws = load_workbook(out)[INFO_SHEET]
    values = {
        row[0]: row[1] for row in ws.iter_rows(values_only=True) if row[0] is not None
    }
    assert values["Package"] == "com.example.pocketdungeon"
    assert values["Version Name"] == "1.5.0"
    assert values["Target SDK"] == "34"
    # exported 컴포넌트 상세 표에 receiver가 나열된다
    kinds = [row[0] for row in ws.iter_rows(values_only=True)]
    assert "receiver" in kinds
    assert "activity" in kinds


def test_unknown_permission_marked_for_manual_check(tmp_path: Path) -> None:
    xml = (
        '<manifest xmlns:android="http://schemas.android.com/apk/res/android"'
        ' package="com.example.x">'
        '<uses-permission android:name="com.example.custom.WEIRD_PERMISSION"/>'
        "</manifest>"
    )
    manifest = tmp_path / "AndroidManifest.xml"
    manifest.write_text(xml, encoding="utf-8")
    out = build_report(parse_xml(manifest), tmp_path / "report.xlsx")
    ws = load_workbook(out)["Audit"]
    row = next(ws.iter_rows(min_row=2, values_only=True))
    assert row[1] == "com.example.custom.WEIRD_PERMISSION"
    assert row[2] == "unknown"
    assert "수동 확인" in row[5]
