# apk-qa-toolkit

> One-command APK permission audit for mobile game QA — extract, classify, and report AndroidManifest permissions to xlsx, and diff permissions between builds.

[![CI](https://github.com/dheogns1222-sketch/apk-qa-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/dheogns1222-sketch/apk-qa-toolkit/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![openpyxl](https://img.shields.io/badge/report-openpyxl-217346)](https://openpyxl.readthedocs.io/)

APK(또는 디코딩된 AndroidManifest.xml)에서 **권한·앱 정보·exported 컴포넌트를 추출**하고,
내장 권한 카탈로그로 **위험도를 분류**해 **xlsx 감사 리포트**를 만드는 QA용 CLI입니다.
빌드 간 **권한 diff**로 "이번 업데이트에서 권한이 늘었는가"를 한 줄로 확인합니다.

---

## 왜 만들었나 — 2008년산 jar에서 원커맨드로

모바일 게임 QA 시절, 매 빌드마다 반복하던 권한 검수 워크플로우는 이랬습니다.

1. APK 압축 해제 → 바이너리 `AndroidManifest.xml` 꺼내기
2. **AXMLPrinter2.jar(2008년산)** 를 bat 파일로 돌려 `Manifest.txt`로 디코딩
3. 디코딩된 XML을 **엑셀에 붙여넣고**, 400여 행짜리 금지/위험 권한 목록과 **눈으로 대조**
4. 결과를 다시 수작업으로 정리해 리포트 공유

빌드 하나에 20~30분, 그마저도 사람 눈에 의존하니 놓치면 그대로 스토어 반려로 이어졌습니다.
이 저장소는 그 워크플로우를 통째로 대체합니다.

| | Before (2024, 수동) | After (apkqa) |
|---|---|---|
| 디코딩 | AXMLPrinter2.jar + bat + java 설치 | pyaxmlparser 내장 파싱 |
| 권한 대조 | 엑셀 400행과 눈으로 매칭 | 내장 카탈로그 자동 분류 |
| 리포트 | 셀 복사·붙여넣기 수작업 | 조건부서식 적용된 xlsx 자동 생성 |
| 업데이트 검수 | 이전 리포트와 육안 비교 | `apkqa diff` 한 줄 |
| 소요 시간 | 빌드당 20~30분 | 수 초 |

```mermaid
flowchart LR
    subgraph Before["Before: 수동 워크플로우"]
        A1[APK 압축 해제] --> A2[AXMLPrinter2.jar<br>bat 실행] --> A3[Manifest.txt] --> A4[엑셀에 붙여넣고<br>육안 대조] --> A5[수작업 리포트]
    end
    subgraph After["After: apkqa"]
        B1[APK 또는<br>AndroidManifest.xml] --> B2[apkqa audit] --> B3[report.xlsx<br>위험 권한 자동 강조]
        B1 --> B4[apkqa diff] --> B5[권한 추가·삭제<br>콘솔 표]
    end
```

## 설치

```bash
pip install -e ".[dev]"   # 저장소 클론 후
```

의존성: [pyaxmlparser](https://github.com/appknox/pyaxmlparser) (바이너리 AXML 파싱), [openpyxl](https://openpyxl.readthedocs.io/) (xlsx 리포트).

## 사용법

### 1) 권한 감사 리포트 생성

```bash
# APK를 직접 넣거나
apkqa audit game_build_1050.apk --out report.xlsx

# 이미 디코딩된 텍스트 매니페스트를 넣어도 된다
apkqa audit examples/AndroidManifest_v2.xml --out report.xlsx
```

```
[apkqa] 대상        : examples/AndroidManifest_v2.xml
[apkqa] 패키지      : com.example.pocketdungeon
[apkqa] 버전        : 1.5.0 (code 10500)
[apkqa] SDK         : min 24 / target 34
[apkqa] 권한        : 총 11개 (dangerous 4개)
[apkqa] exported    : 3개 컴포넌트
         ! android.permission.POST_NOTIFICATIONS
         ! android.permission.CAMERA
         ! android.permission.ACCESS_FINE_LOCATION
         ! android.permission.ACCESS_COARSE_LOCATION
[apkqa] 리포트 저장 : report.xlsx
```

생성되는 xlsx:

- **Audit 시트** — 권한 / 보호 수준 / 용도 / QA 확인 포인트 / 판정. dangerous 권한 행은 조건부서식으로 붉게 강조. 자동 필터·틀고정 적용.
- **App Info 시트** — 패키지·버전·SDK와 exported 컴포넌트(외부 앱이 호출 가능한 진입점) 목록.

### 2) 빌드 간 권한 diff (업데이트 QA)

```bash
apkqa diff examples/AndroidManifest_v1.xml examples/AndroidManifest_v2.xml
```

```
[apkqa] 권한 diff: com.example.pocketdungeon 1.4.2  ->  com.example.pocketdungeon 1.5.0
----------------------------------------------------------------------------------------------------
 [+] android.permission.ACCESS_COARSE_LOCATION           dangerous  대략적 위치(기지국/Wi-Fi) 수집
 [+] android.permission.ACCESS_FINE_LOCATION             dangerous  정밀 위치(GPS) 수집 (위치 기반 이벤트, 지역 매칭)
 [+] android.permission.CAMERA                           dangerous  카메라 촬영 (프로필 사진, AR 모드, QR 스캔 등)
----------------------------------------------------------------------------------------------------
 추가 3 / 삭제 0 / 유지 8

 경고: dangerous 권한 3개 추가됨 — QA 확인 포인트:
   ! android.permission.CAMERA [확인 필요 (런타임 동의)]
     런타임 권한 팝업 문구·거부 시 대체 흐름 확인. 개인정보처리방침에 카메라 이용 목적 고지 필수.
   ...
```

CI 게이트로 쓰려면 `--fail-on-dangerous`를 붙이면 dangerous 권한 추가 시 종료 코드 1을 반환합니다.

## 권한 카탈로그 (발췌)

`src/apkqa/catalog.py`에 dangerous 35종 + normal/signature 13종을 내장했습니다.
스토어 심사·개인정보 고지 관점의 QA 확인 포인트를 함께 담았습니다.

| 권한 | 보호 수준 | 용도 | QA 확인 포인트 |
|---|---|---|---|
| `CAMERA` | dangerous | 카메라 촬영 (AR 모드, QR 스캔 등) | 권한 거부 시 대체 흐름, 개인정보처리방침 고지 |
| `ACCESS_FINE_LOCATION` | dangerous | 정밀 위치 수집 | 팝업 전 목적 안내, 미성년자 대상 앱 정책 강화 |
| `READ_CALL_LOG` | dangerous | 통화 기록 읽기 | 기본 전화 앱이 아니면 심사 반려 — 즉시 제거 검토 |
| `RECEIVE_SMS` | dangerous | 인증번호 자동 입력 | SMS Retriever API로 권한 없이 대체 가능 |
| `READ_EXTERNAL_STORAGE` | dangerous | 저장소 읽기 | targetSdk 33+ 는 READ_MEDIA_* 세분화 대응 확인 |
| `INTERNET` | normal | 네트워크 통신 | 오프라인 진입·복귀 예외 처리 테스트 |
| `com.android.vending.BILLING` | normal | 인앱 결제 | 결제 중단 시 미지급/중복 지급 테스트 |
| `REQUEST_INSTALL_PACKAGES` | signature | 외부 APK 설치 | 스토어 배포 전 반드시 제거 |

카탈로그에 없는 권한은 `unknown`으로 분류되어 "수동 확인" 판정을 받습니다 — 자동화가 판단을 대신하는 게 아니라, 사람이 봐야 할 곳을 좁혀 주는 도구라는 원칙입니다.

## 예제

`examples/`에 가상 게임 앱(com.example.pocketdungeon)의 매니페스트 2종이 있습니다.
v1.4.2 → v1.5.0 업데이트에서 AR 사진 모드·위치 이벤트가 추가되며 CAMERA·위치 권한이 새로 선언된 시나리오입니다.
`examples/report.xlsx`는 v2 매니페스트로 실제 생성한 리포트입니다.

## 프로젝트 구조

```
apk-qa-toolkit/
├── src/apkqa/
│   ├── cli.py        # audit / diff 서브커맨드
│   ├── parser.py     # APK(pyaxmlparser) · 텍스트 XML 공용 파서
│   ├── catalog.py    # 권한 카탈로그 (보호 수준·용도·QA 확인 포인트)
│   ├── diffing.py    # 빌드 간 권한 비교
│   └── report.py     # openpyxl xlsx 리포트
├── examples/         # 가상 앱 매니페스트 v1/v2 + 생성된 report.xlsx
├── tests/            # pytest 24개 (APK 바이너리 경로는 모킹)
└── .github/workflows/ci.yml
```

## 테스트 / CI

```bash
ruff check .
pytest
```

- 실제 APK 바이너리는 저장소에 커밋하지 않습니다(`.gitignore`의 `*.apk`). APK 파싱 분기는 단위테스트에서 모킹으로 검증합니다.
- GitHub Actions에서 Python 3.10–3.12 매트릭스로 ruff + pytest + CLI 스모크 테스트를 돌립니다.

## 한계

- 텍스트 매니페스트 입력은 표준 XML이어야 합니다 (aapt2 dump 출력 형식은 미지원).
- split APK(App Bundle 분할 설치본)는 base APK만 감사합니다.
- exported 판정은 `android:exported` 명시 선언 기준입니다. targetSdk 31 미만의 암시적 exported(인텐트 필터만 있는 경우)는 별도 확인이 필요합니다.

## License

[MIT](LICENSE) © 2026 dheogns1222
