"""openpyxl 기반 xlsx 감사 리포트 생성.

- 시트 1 'Audit': 권한별 보호 수준·용도·QA 확인 포인트·판정.
  dangerous 행은 조건부서식(붉은 계열)으로 자동 강조.
- 시트 2 'App Info': 패키지·버전·SDK·exported 컴포넌트.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from apkqa import catalog
from apkqa.parser import ManifestInfo

AUDIT_SHEET = "Audit"
INFO_SHEET = "App Info"

AUDIT_HEADERS = ("No", "권한", "보호 수준", "용도", "QA 확인 포인트", "판정")
AUDIT_WIDTHS = (6, 52, 12, 44, 62, 26)

_HEADER_FILL = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
_HEADER_FONT = Font(name="맑은 고딕", bold=True, color="FFFFFF", size=10)
_BODY_FONT = Font(name="맑은 고딕", size=10)
_DANGER_FILL = PatternFill(start_color="FCE4E4", end_color="FCE4E4", fill_type="solid")
_DANGER_FONT = Font(name="맑은 고딕", size=10, color="9C0006")
_THIN_BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)
_WRAP = Alignment(vertical="top", wrap_text=True)
_CENTER = Alignment(horizontal="center", vertical="top")

#: 보호 수준 → 판정 문구
_JUDGEMENTS = {
    catalog.DANGEROUS: "확인 필요 (런타임 동의)",
    catalog.SIGNATURE: "제거/사유 검토",
    catalog.NORMAL: "통과",
    catalog.UNKNOWN: "수동 확인 (카탈로그 미등록)",
}


def judgement_for(level: str) -> str:
    """보호 수준에 대한 판정 문구."""
    return _JUDGEMENTS.get(level, _JUDGEMENTS[catalog.UNKNOWN])


def _write_header(ws: Worksheet, row: int, headers: tuple[str, ...]) -> None:
    for col, title in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=title)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = _THIN_BORDER


def _build_audit_sheet(ws: Worksheet, info: ManifestInfo) -> None:
    _write_header(ws, 1, AUDIT_HEADERS)
    for col, width in enumerate(AUDIT_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A2"

    for idx, permission in enumerate(info.permissions, start=1):
        entry = catalog.lookup(permission)
        level = entry.protection_level if entry else catalog.UNKNOWN
        purpose = entry.purpose if entry else "-"
        checkpoint = (
            entry.qa_checkpoint
            if entry
            else "카탈로그 미등록 권한 — 공식 문서와 선언 사유를 수동 확인"
        )
        row = idx + 1
        values = (idx, permission, level, purpose, checkpoint, judgement_for(level))
        for col, value in enumerate(values, start=1):
            cell = ws.cell(row=row, column=col, value=value)
            cell.font = _BODY_FONT
            cell.border = _THIN_BORDER
            cell.alignment = _CENTER if col in (1, 3) else _WRAP

    last_row = len(info.permissions) + 1
    if last_row >= 2:
        # dangerous 행 전체를 붉은 계열로 강조하는 조건부서식
        ws.conditional_formatting.add(
            f"A2:F{last_row}",
            FormulaRule(
                formula=[f'$C2="{catalog.DANGEROUS}"'],
                fill=_DANGER_FILL,
                font=_DANGER_FONT,
            ),
        )
    ws.auto_filter.ref = f"A1:F{max(last_row, 2)}"


def _build_info_sheet(ws: Worksheet, info: ManifestInfo) -> None:
    dangerous_count = sum(1 for p in info.permissions if catalog.is_dangerous(p))
    pairs = (
        ("Source", info.source or "-"),
        ("Package", info.package or "-"),
        ("Version Name", info.version_name or "-"),
        ("Version Code", info.version_code or "-"),
        ("Min SDK", info.min_sdk or "-"),
        ("Target SDK", info.target_sdk or "-"),
        ("Permissions (total)", str(len(info.permissions))),
        ("Permissions (dangerous)", str(dangerous_count)),
        ("Exported Components", str(len(info.exported_components))),
    )
    _write_header(ws, 1, ("항목", "값"))
    for row, (label, value) in enumerate(pairs, start=2):
        label_cell = ws.cell(row=row, column=1, value=label)
        label_cell.font = Font(name="맑은 고딕", size=10, bold=True)
        label_cell.border = _THIN_BORDER
        value_cell = ws.cell(row=row, column=2, value=value)
        value_cell.font = _BODY_FONT
        value_cell.border = _THIN_BORDER

    # exported 컴포넌트 상세 표 — 외부 앱이 호출 가능한 진입점이므로 보안 QA 대상
    start = len(pairs) + 3
    _write_header(ws, start, ("Exported 종류", "컴포넌트 이름"))
    if info.exported_components:
        for offset, component in enumerate(info.exported_components, start=1):
            row = start + offset
            kind_cell = ws.cell(row=row, column=1, value=component.kind)
            name_cell = ws.cell(row=row, column=2, value=component.name)
            for cell in (kind_cell, name_cell):
                cell.font = _BODY_FONT
                cell.border = _THIN_BORDER
    else:
        ws.cell(row=start + 1, column=1, value="(없음)").font = _BODY_FONT

    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 64
    ws.freeze_panes = "A2"


def build_report(info: ManifestInfo, out: str | Path) -> Path:
    """감사 리포트 xlsx를 생성하고 저장 경로를 반환한다."""
    out = Path(out)
    workbook = Workbook()
    audit_ws = workbook.active
    audit_ws.title = AUDIT_SHEET
    _build_audit_sheet(audit_ws, info)
    _build_info_sheet(workbook.create_sheet(INFO_SHEET), info)
    out.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(out)
    return out
