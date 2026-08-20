# apk-qa-toolkit

APK나 AndroidManifest.xml에서 권한을 뽑아 위험도를 분류하고 xlsx 리포트로 정리하는 QA용 CLI다. 빌드 간 권한 diff도 한 줄로 뽑아준다.

[![CI](https://github.com/dheogns1222-sketch/apk-qa-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/dheogns1222-sketch/apk-qa-toolkit/actions/workflows/ci.yml)

## 문제

모바일 게임 QA에서 권한 검수는 빌드마다 반복됐다. 순서는 이랬다.

1. APK 압축을 풀어 바이너리 `AndroidManifest.xml`을 꺼낸다.
2. 2008년에 나온 `AXMLPrinter2.jar`를 bat 파일로 돌려 텍스트로 디코딩한다.
3. 디코딩된 XML을 엑셀에 붙여넣고 400여 행짜리 금지·위험 권한 목록과 눈으로 대조한다.
4. 대조 결과를 다시 손으로 정리해 리포트를 공유한다.

빌드 하나에 20~30분이 걸렸고, 대조를 사람 눈에 맡기다 보니 권한 하나를 놓치면 스토어 심사에서 반려로 돌아왔다. 신규 위치 권한이 슬쩍 추가된 업데이트 빌드를 뒤늦게 발견한 적도 있다. 이 도구는 이 워크플로우를 명령 두 개로 줄인다.

## 설치

```bash
pip install -e ".[dev]"
```

의존성은 [pyaxmlparser](https://github.com/appknox/pyaxmlparser)(바이너리 AXML 파싱)와 [openpyxl](https://openpyxl.readthedocs.io/)(xlsx 리포트) 둘뿐이다.

## 실제로 돌려보면

`examples/`에 가상 게임 앱(`com.example.pocketdungeon`) 매니페스트 두 벌이 있다. v1.4.2에서 v1.5.0으로 올라가며 AR 사진 모드와 위치 기반 이벤트가 추가된 것으로 가정한 시나리오다.

### 권한 감사

```bash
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

`report.xlsx`는 시트 두 장이다. Audit 시트는 권한마다 보호 수준·용도·QA 확인 포인트·판정을 한 행씩 적고, dangerous 행은 조건부서식으로 붉게 강조한다. App Info 시트는 패키지·버전·SDK와 exported 컴포넌트(외부 앱이 호출할 수 있는 진입점) 목록을 담는다. `examples/report.xlsx`가 위 명령으로 실제 생성한 파일이다.

APK 파일을 그대로 넣어도 동작한다. `apkqa audit game_build.apk --out report.xlsx`처럼 확장자만 보고 pyaxmlparser 경로로 자동 분기한다.

### 빌드 간 권한 diff

업데이트 QA에서 가장 먼저 봐야 할 건 "이번에 권한이 늘었나"다.

```bash
apkqa diff examples/AndroidManifest_v1.xml examples/AndroidManifest_v2.xml
```

```
[apkqa] 권한 diff: com.example.pocketdungeon 1.4.2  ->  com.example.pocketdungeon 1.5.0
----------------------------------------------------------------------------------------------------
 [+] android.permission.ACCESS_COARSE_LOCATION            dangerous  대략적 위치(기지국/Wi-Fi) 수집
 [+] android.permission.ACCESS_FINE_LOCATION              dangerous  정밀 위치(GPS) 수집 (위치 기반 이벤트, 지역 매칭)
 [+] android.permission.CAMERA                            dangerous  카메라 촬영 (프로필 사진, AR 모드, QR 스캔 등)
----------------------------------------------------------------------------------------------------
 추가 3 / 삭제 0 / 유지 8

 경고: dangerous 권한 3개 추가됨 - QA 확인 포인트:
   ! android.permission.ACCESS_COARSE_LOCATION [확인 필요 (런타임 동의)]
     FINE과 동시 선언 시 사용자가 '대략적 위치만' 선택하는 흐름(안드로이드 12+)을 테스트.
   ! android.permission.ACCESS_FINE_LOCATION [확인 필요 (런타임 동의)]
     위치 수집 목적을 권한 팝업 전에 안내하는지 확인. 미성년자 대상 앱은 정책 강화 대상.
   ! android.permission.CAMERA [확인 필요 (런타임 동의)]
     런타임 팝업 문구·거부 시 대체 흐름 확인. 개인정보처리방침에 카메라 이용 목적 고지 필수.
```

`--fail-on-dangerous`를 붙이면 dangerous 권한이 추가됐을 때 종료 코드 1을 반환한다. CI 파이프라인에 게이트로 물려 쓰라고 넣었다. 종료 코드는 세 가지로 나눴다. 정상은 0, dangerous 권한 추가 감지(`--fail-on-dangerous` 사용 시)는 1, 파일을 못 읽거나 매니페스트 형식이 아니면 2다.

```
$ apkqa audit nonexistent.xml
[apkqa] 오류: 파일이 존재하지 않습니다: nonexistent.xml
$ echo $?
2
```

## 설계 판단

파서는 APK 경로와 텍스트 XML 경로를 분기하되, 둘 다 같은 `ManifestInfo` 데이터클래스로 수렴시켰다. 그래서 리포트·diff·카탈로그 로직은 입력이 APK였는지 디코딩된 XML이었는지 신경 쓸 필요가 없다.

권한 카탈로그는 외부 DB나 API를 붙이지 않고 파이썬 딕셔너리로 내장했다. dangerous 35종, normal/signature 13종을 AOSP 공식 protection level 기준으로 손으로 분류해 넣었다. 카탈로그에 없는 권한은 '수동 확인' 판정을 받는다. 자동화가 판단을 대신하는 게 아니라 사람이 봐야 할 곳을 좁혀주는 도구라서, 모르는 건 모른다고 표시하는 쪽을 택했다.

## 이 도구가 못 하는 것

- 텍스트 매니페스트 입력은 표준 XML이어야 한다. `aapt2 dump xmltree` 같은 비표준 출력 형식은 못 읽는다.
- split APK(App Bundle 분할 설치본)는 base APK만 감사한다. 기능 모듈에 선언된 권한은 보지 못한다.
- exported 판정은 `android:exported` 명시 선언만 본다. targetSdk 31 미만에서 인텐트 필터만으로 암시적으로 exported되는 컴포넌트는 잡지 못하므로 별도 확인이 필요하다.
- 카탈로그는 고정 목록이다. 새 안드로이드 버전에서 권한이 추가되면 `catalog.py`를 직접 갱신해야 한다. 권한 데이터베이스를 실시간으로 동기화하지는 않는다.
- 스토어 심사 통과를 보장하지 않는다. 확인해야 할 지점을 좁혀줄 뿐, 최종 판단과 개인정보처리방침 작성은 사람 몫이다.

## 테스트

```bash
ruff check .
pytest
```

pytest 31개가 모듈별로 나뉘어 있다(parser 10, catalog 7, cli 5, report 5, diff 4). 실제 APK 바이너리는 저장소에 커밋하지 않는다(`.gitignore`의 `*.apk`). APK 파싱 분기, 깨진 APK를 넣었을 때의 오류 처리는 단위테스트에서 모킹으로 검증한다. GitHub Actions에서 Python 3.10~3.12 매트릭스로 ruff, pytest, CLI 스모크 테스트를 돌린다.

## License

[MIT](LICENSE) © 2026 dheogns1222
