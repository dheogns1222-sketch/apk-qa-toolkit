"""두 매니페스트(또는 APK) 간 권한 diff.

업데이트 빌드 QA의 핵심 체크: "이번 버전에서 권한이 새로 늘었는가?"
새 dangerous 권한은 스토어 심사·개인정보처리방침 갱신·런타임 권한 UX
테스트가 전부 따라오므로, 추가분을 가장 먼저 드러낸다.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from apkqa import catalog


@dataclass
class PermissionDiff:
    """권한 목록 비교 결과 (모두 이름순 정렬)."""

    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)

    @property
    def added_dangerous(self) -> list[str]:
        """추가된 권한 중 dangerous 보호 수준인 것."""
        return [p for p in self.added if catalog.is_dangerous(p)]

    @property
    def has_changes(self) -> bool:
        return bool(self.added or self.removed)


def diff_permissions(old: Iterable[str], new: Iterable[str]) -> PermissionDiff:
    """이전/신규 권한 목록을 비교한다."""
    old_set = set(old)
    new_set = set(new)
    return PermissionDiff(
        added=sorted(new_set - old_set),
        removed=sorted(old_set - new_set),
        kept=sorted(old_set & new_set),
    )
