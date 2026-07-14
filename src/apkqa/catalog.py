"""안드로이드 권한 카탈로그.

모바일 게임 QA에서 반복적으로 검증하는 권한을 내장 데이터로 정리했다.
각 권한에 대해 보호 수준(protection level), 용도, QA 확인 포인트
(스토어 심사·개인정보 고지 관점)를 매핑한다.

보호 수준 분류 기준: AOSP 공식 protection level.
- dangerous: 런타임 동의 필요. 스토어 심사·개인정보처리방침 고지 대상.
- normal: 설치 시 자동 허용. 단, 광고 ID 등 일부는 스토어 신고 대상.
- signature: 일반 앱이 가지면 안 되거나(시스템 권한) 스토어 특별 승인이 필요.
"""

from __future__ import annotations

from dataclasses import dataclass

DANGEROUS = "dangerous"
NORMAL = "normal"
SIGNATURE = "signature"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class PermissionInfo:
    """권한 하나에 대한 카탈로그 항목."""

    name: str
    protection_level: str
    purpose: str
    qa_checkpoint: str


def _d(name: str, purpose: str, qa: str) -> PermissionInfo:
    return PermissionInfo(name, DANGEROUS, purpose, qa)


def _n(name: str, purpose: str, qa: str) -> PermissionInfo:
    return PermissionInfo(name, NORMAL, purpose, qa)


def _s(name: str, purpose: str, qa: str) -> PermissionInfo:
    return PermissionInfo(name, SIGNATURE, purpose, qa)


_ENTRIES: tuple[PermissionInfo, ...] = (
    # ---- dangerous: 카메라 / 마이크 ----
    _d(
        "android.permission.CAMERA",
        "카메라 촬영 (프로필 사진, AR 모드, QR 스캔 등)",
        "런타임 팝업 문구·거부 시 대체 흐름 확인. 개인정보처리방침에 카메라 이용 목적 고지 필수.",
    ),
    _d(
        "android.permission.RECORD_AUDIO",
        "마이크 녹음 (보이스챗, 음성 명령)",
        "실제 녹음 기능이 없으면 제거 요청. 스토어 데이터 안전(Data safety) 섹션 신고 대상.",
    ),
    # ---- dangerous: 위치 ----
    _d(
        "android.permission.ACCESS_FINE_LOCATION",
        "정밀 위치(GPS) 수집 (위치 기반 이벤트, 지역 매칭)",
        "위치 수집 목적을 권한 팝업 전에 안내하는지 확인. 미성년자 대상 앱은 정책 강화 대상.",
    ),
    _d(
        "android.permission.ACCESS_COARSE_LOCATION",
        "대략적 위치(기지국/Wi-Fi) 수집",
        "FINE과 동시 선언 시 사용자가 '대략적 위치만' 선택하는 흐름(안드로이드 12+)을 테스트.",
    ),
    _d(
        "android.permission.ACCESS_BACKGROUND_LOCATION",
        "백그라운드 위치 수집",
        "구글플레이 사전 신고·심사 필수 권한. 게임에서 필요한 경우가 거의 없어 선언 사유부터 검증.",
    ),
    # ---- dangerous: 연락처 / 계정 ----
    _d(
        "android.permission.READ_CONTACTS",
        "주소록 읽기 (친구 초대 기능)",
        "주소록 업로드 여부·범위를 개인정보처리방침에 고지했는지 확인. 최소 수집 원칙 검토.",
    ),
    _d(
        "android.permission.WRITE_CONTACTS",
        "주소록 수정",
        "게임 앱에서 필요한 사례가 드묾. SDK가 끌고 들어온 권한인지 병합 매니페스트 추적.",
    ),
    _d(
        "android.permission.GET_ACCOUNTS",
        "기기 등록 계정 목록 조회",
        "구형 로그인 SDK 잔재인 경우가 많음. 최신 로그인 방식(토큰 기반)으로 대체 가능한지 확인.",
    ),
    # ---- dangerous: 캘린더 ----
    _d(
        "android.permission.READ_CALENDAR",
        "캘린더 일정 읽기",
        "이벤트 알림 목적이라면 알림 권한으로 대체 가능한지 검토. 선언 사유 문서화.",
    ),
    _d(
        "android.permission.WRITE_CALENDAR",
        "캘린더 일정 등록",
        "사용자 동의 없는 일정 자동 등록은 스토어 정책 위반 소지. 등록 전 확인 UI 필수.",
    ),
    # ---- dangerous: 전화 ----
    _d(
        "android.permission.READ_PHONE_STATE",
        "통화 상태·기기 식별자 조회 (구형 SDK의 기기 식별)",
        "안드로이드 10+는 IMEI 접근 불가. 광고 SDK 구버전 흔적인지 확인 후 제거 검토.",
    ),
    _d(
        "android.permission.READ_PHONE_NUMBERS",
        "전화번호 조회",
        "본인인증은 통신사 인증 SDK로 대체 가능. 수집 시 개인정보 항목 고지 필수.",
    ),
    _d(
        "android.permission.CALL_PHONE",
        "다이얼러 없이 직접 전화 발신",
        "고객센터 연결은 인텐트(ACTION_DIAL)로 충분. 직접 발신 권한은 제거 요청 대상.",
    ),
    _d(
        "android.permission.ANSWER_PHONE_CALLS",
        "전화 수신 응답 제어",
        "게임 앱에 부적합한 권한. 선언되어 있다면 원인 SDK를 추적해 제거.",
    ),
    _d(
        "android.permission.READ_CALL_LOG",
        "통화 기록 읽기",
        "구글플레이 민감 권한 그룹 — 기본 전화 앱이 아니면 심사 반려 사유. 즉시 제거 검토.",
    ),
    _d(
        "android.permission.WRITE_CALL_LOG",
        "통화 기록 수정",
        "구글플레이 민감 권한 그룹 — 기본 전화 앱이 아니면 심사 반려 사유. 즉시 제거 검토.",
    ),
    _d(
        "com.android.voicemail.permission.ADD_VOICEMAIL",
        "음성사서함 추가",
        "게임 앱에 부적합한 권한. 선언 자체가 이상 신호이므로 원인 추적.",
    ),
    _d(
        "android.permission.USE_SIP",
        "SIP 인터넷 전화",
        "게임 앱에 부적합한 권한. 선언되어 있다면 제거 요청.",
    ),
    # ---- dangerous: SMS ----
    _d(
        "android.permission.SEND_SMS",
        "SMS 발송",
        "구글플레이 민감 권한 그룹 — 과금 사고 위험. 기본 SMS 앱이 아니면 심사 반려 사유.",
    ),
    _d(
        "android.permission.RECEIVE_SMS",
        "SMS 수신 감지 (인증번호 자동 입력)",
        "인증번호 자동 입력은 SMS Retriever API로 권한 없이 구현 가능. 대체 후 제거 권고.",
    ),
    _d(
        "android.permission.READ_SMS",
        "SMS 읽기",
        "구글플레이 민감 권한 그룹. 인증 목적이라면 SMS Retriever API로 대체 후 제거.",
    ),
    _d(
        "android.permission.RECEIVE_MMS",
        "MMS 수신 감지",
        "게임 앱에 부적합한 권한. 선언되어 있다면 원인 SDK 추적 후 제거.",
    ),
    _d(
        "android.permission.RECEIVE_WAP_PUSH",
        "WAP 푸시 수신",
        "게임 앱에 부적합한 권한. 선언되어 있다면 원인 SDK 추적 후 제거.",
    ),
    # ---- dangerous: 저장소 / 미디어 ----
    _d(
        "android.permission.READ_EXTERNAL_STORAGE",
        "외부 저장소 읽기 (스크린샷 첨부, 프로필 이미지)",
        "안드로이드 13+에서는 READ_MEDIA_* 로 세분화됨. targetSdk 33+ 대응 여부 확인.",
    ),
    _d(
        "android.permission.WRITE_EXTERNAL_STORAGE",
        "외부 저장소 쓰기",
        "안드로이드 10+ Scoped Storage에서 사실상 무의미. maxSdkVersion 제한 또는 제거 확인.",
    ),
    _d(
        "android.permission.READ_MEDIA_IMAGES",
        "사진 접근 (안드로이드 13+)",
        "안드로이드 14+의 '일부 사진만 선택' 흐름 테스트. 포토 피커로 대체 가능하면 제거 권고.",
    ),
    _d(
        "android.permission.READ_MEDIA_VIDEO",
        "동영상 접근 (안드로이드 13+)",
        "실제 동영상 업로드 기능이 있는지 확인. 없으면 제거 요청.",
    ),
    _d(
        "android.permission.READ_MEDIA_AUDIO",
        "오디오 파일 접근 (안드로이드 13+)",
        "커스텀 BGM 등 실제 기능 유무 확인. 없으면 제거 요청.",
    ),
    # ---- dangerous: 센서 / 활동 ----
    _d(
        "android.permission.BODY_SENSORS",
        "심박 등 신체 센서 접근",
        "게임 앱에서 드문 권한. 헬스 연동 기능이 없다면 제거 요청.",
    ),
    _d(
        "android.permission.ACTIVITY_RECOGNITION",
        "신체 활동 인식 (걸음 수 등)",
        "만보기형 이벤트가 있는 경우만 정당. 데이터 안전 섹션 신고 대상.",
    ),
    # ---- dangerous: 근거리 통신 ----
    _d(
        "android.permission.BLUETOOTH_SCAN",
        "블루투스 기기 검색 (안드로이드 12+)",
        "neverForLocation 플래그 유무 확인 — 없으면 위치 권한으로 간주되어 고지 의무 발생.",
    ),
    _d(
        "android.permission.BLUETOOTH_CONNECT",
        "블루투스 기기 연결 (안드로이드 12+)",
        "컨트롤러/주변기기 연동 기능이 있는지 확인. 권한 거부 시 크래시 없는지 테스트.",
    ),
    _d(
        "android.permission.BLUETOOTH_ADVERTISE",
        "블루투스 광고 송출 (안드로이드 12+)",
        "근거리 멀티플레이 기능이 없다면 제거 요청.",
    ),
    _d(
        "android.permission.NEARBY_WIFI_DEVICES",
        "주변 Wi-Fi 기기 탐색 (안드로이드 13+)",
        "neverForLocation 플래그 확인. 근거리 통신 기능이 없으면 제거 요청.",
    ),
    # ---- dangerous: 알림 ----
    _d(
        "android.permission.POST_NOTIFICATIONS",
        "알림 표시 (안드로이드 13+)",
        "거부 상태의 푸시 유도 UX·재요청 시점 테스트. 야간 광고성 푸시는 정보통신망법 준수 확인.",
    ),
    # ---- normal ----
    _n(
        "android.permission.INTERNET",
        "네트워크 통신 (필수 기반 권한)",
        "오프라인 상태 진입·복귀 시 예외 처리(재접속 팝업, 데이터 유실) 테스트.",
    ),
    _n(
        "android.permission.ACCESS_NETWORK_STATE",
        "네트워크 연결 상태 확인",
        "Wi-Fi ↔ 셀룰러 전환 시 다운로드 이어받기 등 상태 전이 테스트.",
    ),
    _n(
        "android.permission.ACCESS_WIFI_STATE",
        "Wi-Fi 상태 확인",
        "대용량 리소스 다운로드 전 'Wi-Fi 권장' 안내가 정상 동작하는지 확인.",
    ),
    _n(
        "android.permission.CHANGE_WIFI_STATE",
        "Wi-Fi 상태 변경",
        "사용자 동의 없이 네트워크 설정을 바꾸는 동작이 없는지 확인.",
    ),
    _n(
        "android.permission.VIBRATE",
        "진동 피드백",
        "설정에서 진동 OFF 시 실제로 꺼지는지 확인.",
    ),
    _n(
        "android.permission.WAKE_LOCK",
        "화면/CPU 절전 방지",
        "장시간 플레이 시 발열·배터리 소모 리그레션 확인.",
    ),
    _n(
        "android.permission.FOREGROUND_SERVICE",
        "포그라운드 서비스 실행 (다운로드 등)",
        "안드로이드 14+는 서비스 타입 선언 필수 — targetSdk 34 대응 확인.",
    ),
    _n(
        "android.permission.RECEIVE_BOOT_COMPLETED",
        "기기 부팅 완료 감지 (알람 복구)",
        "부팅 직후 자동 실행 동작이 스토어 백그라운드 정책에 저촉되지 않는지 확인.",
    ),
    _n(
        "com.android.vending.BILLING",
        "구글플레이 인앱 결제",
        "결제 중단·네트워크 끊김 시 아이템 미지급/중복 지급 여부 테스트. 미성년자 결제 고지 확인.",
    ),
    _n(
        "com.google.android.gms.permission.AD_ID",
        "광고 ID 수집 (안드로이드 13+)",
        "스토어 데이터 안전 섹션의 광고 ID 신고와 실제 선언이 일치하는지 확인.",
    ),
    # ---- signature / 특별 승인 ----
    _s(
        "android.permission.SYSTEM_ALERT_WINDOW",
        "다른 앱 위에 그리기 (오버레이)",
        "스토어 심사 민감 권한. 게임 가이드 오버레이 등 명확한 사유가 없으면 제거 요청.",
    ),
    _s(
        "android.permission.REQUEST_INSTALL_PACKAGES",
        "외부 APK 설치 요청",
        "구글플레이 정책상 고위험 — 자체 업데이트 로직이 있다면 스토어 배포 전 반드시 제거.",
    ),
    _s(
        "android.permission.MANAGE_EXTERNAL_STORAGE",
        "모든 파일 접근",
        "구글플레이 특별 승인(사유서) 필요. 게임은 승인 사례가 거의 없어 선언 즉시 반려 위험.",
    ),
)

#: 전체 카탈로그. 키는 권한의 전체 이름(full qualified name).
CATALOG: dict[str, PermissionInfo] = {entry.name: entry for entry in _ENTRIES}


def normalize(name: str) -> str:
    """짧은 이름(CAMERA)을 전체 이름(android.permission.CAMERA)으로 정규화한다."""
    name = name.strip()
    if "." not in name:
        return f"android.permission.{name}"
    return name


def lookup(name: str) -> PermissionInfo | None:
    """권한 이름으로 카탈로그 항목을 찾는다. 미등록 권한이면 None."""
    return CATALOG.get(normalize(name))


def classify(name: str) -> str:
    """권한의 보호 수준을 반환한다. 카탈로그에 없으면 'unknown'."""
    info = lookup(name)
    return info.protection_level if info else UNKNOWN


def is_dangerous(name: str) -> bool:
    """dangerous 보호 수준 권한인지 여부."""
    return classify(name) == DANGEROUS


def dangerous_permissions() -> tuple[str, ...]:
    """카탈로그에 등록된 dangerous 권한 이름 목록."""
    return tuple(e.name for e in _ENTRIES if e.protection_level == DANGEROUS)
