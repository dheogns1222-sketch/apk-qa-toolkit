"""CLI 엔드투엔드 테스트 (텍스트 매니페스트 경로)."""

from __future__ import annotations

from pathlib import Path

import pytest
from openpyxl import load_workbook

from apkqa.cli import main


def test_cli_audit_creates_reopenable_xlsx(
    manifest_v2: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "audit" / "report.xlsx"
    exit_code = main(["audit", str(manifest_v2), "--out", str(out)])
    assert exit_code == 0
    assert out.is_file()
    workbook = load_workbook(out)
    assert set(workbook.sheetnames) == {"Audit", "App Info"}
    captured = capsys.readouterr()
    assert "com.example.pocketdungeon" in captured.out
    assert "android.permission.CAMERA" in captured.out


def test_cli_diff_prints_added_permissions(
    manifest_v1: Path, manifest_v2: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["diff", str(manifest_v1), str(manifest_v2)])
    assert exit_code == 0
    output = capsys.readouterr().out
    assert "[+] android.permission.CAMERA" in output
    assert "[+] android.permission.ACCESS_FINE_LOCATION" in output
    assert "dangerous" in output
    assert "추가 3" in output


def test_cli_diff_fail_on_dangerous(manifest_v1: Path, manifest_v2: Path) -> None:
    exit_code = main(["diff", str(manifest_v1), str(manifest_v2), "--fail-on-dangerous"])
    assert exit_code == 1


def test_cli_diff_same_file_no_changes(
    manifest_v1: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["diff", str(manifest_v1), str(manifest_v1), "--fail-on-dangerous"])
    assert exit_code == 0
    assert "권한 변경 없음" in capsys.readouterr().out


def test_cli_audit_missing_file_returns_error_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exit_code = main(["audit", str(tmp_path / "nope.xml"), "--out", str(tmp_path / "r.xlsx")])
    assert exit_code == 2
    assert "오류" in capsys.readouterr().err
