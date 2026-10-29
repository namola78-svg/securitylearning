# 고정 RDF 검증과 로컬 HTML 생성의 단일 실행 경로

**상태: PRIVATE_CANDIDATE / publicationDecision=HOLD / rightsStatus=UNKNOWN.**

SEC-10 정책: 외부 전문가 승인은 비공개 후보 개발의 필수 선행조건이 아니다. 그러나 공식 출처·권리/라이선스·의미 및 공식 매핑·Canonical Authority·운영 공개 게이트는 계속 독립적으로 적용한다.

## 해결한 신뢰 경계

기존 `editorial_rdf_navigation_preview.py --input candidate.json`은 형식·HOLD·관계 정합성을 검사하지만, 입력 파일이 실제 고정 원본을 읽고 RDF/SHACL에 통과해 만들어졌다는 **출처를 독립 인증하지 못한다**. 입력 속 `PRIVATE_CANDIDATE` 문자열은 권한 증거가 아니다.

신규 `editorial_rdf_navigation_verified_preview.py`는 임의의 JSON 입력 옵션을 제공하지 않는다.

1. 저장소 밖의 존재하지 않는 `.html` 경로만 허용하며 기존 파일 덮어쓰기·저장소 내 출력을 거부한다.
2. 같은 프로세스에서 기존 `editorial_rdf_navigation.run()`을 1회 호출한다. 이 함수는 고정 입력 핀, 편집 RDF/선언 RDF의 SHACL·named graph/33개 JOIN 선언 메타데이터 경계를 검증한다.
3. 별도 임시 디렉터리에서 생성한 JSON과 메모리상의 보고서가 일치하는지 확인한다. 입력 JSON을 외부에서 받지 않고 종료 시 임시 파일을 삭제한다.
4. 기존 renderer로 HOLD/UNKNOWN·직접 관계·색인 전체성·escaping 검사를 수행한 다음 새 로컬 HTML을 exclusive create한다. 실패하거나 검증기가 누락되면 HTML을 작성하지 않는다.
5. 공개 웹 라우트, API, HTTP 서버, Vercel, DB, 운영 데이터, learner Evidence 및 Canonical Authority와 연결하지 않는다. HTML이나 중간 JSON을 공개 서버·CI 아티팩트로 업로드하지 않는다.

## 재현 명령

저장소 전체의 PR HEAD와 `ontology/editorial-rdf-v1/requirements.lock`에 고정된 엔진이 준비된 환경에서, 저장소 외부의 **새 HTML 경로**를 지정한다.

```bash
python scripts/editorial_rdf_navigation_verified_preview.py --output /tmp/sl-verified-preview-unique.html
python -m unittest discover -s tests -p test_editorial_rdf_navigation_verified_preview.py -v
```

Windows PowerShell에서는 예를 들어 `--output "$env:TEMP\sl-verified-preview-new.html"`로 실행한다. 기존 파일이 있으면 다른 파일명을 사용한다. 로컬 파일을 공유하거나 웹 경로에 노출하지 않는다.

## 검증 현황 — 2026-10-29 KST

- 현 작업 환경 Python 3.13.5, RDFLib 7.5.0에서 **전체 신규+기존 합성 테스트 24/24 PASS** (기존 탐색 5, HTML renderer 11, 신규 검증-생성 결속 8). 신규 모듈과 테스트 Python 구문 검사 PASS.
- 신규 8개는 정상/동일 실행 결속, 임시 JSON 제거, SHACL 실패 시 HTML 미생성, 위조 승인/보고서 변조 거부, 기존 파일 보존, 비-HTML/저장소 내부 경로 거부, 외부 JSON 옵션 거부를 확인한다. 테스트의 RDF 생성은 합성/mock이며 **실제 SHACL 통합 PASS가 아니다**.
- **NOT_RUN**: 실제 전체 고정 입력 재생성 및 pySHACL 0.30.1 실행(현재 격리 환경에 pySHACL 및 설치 가능한 패키지 접근 부재), 브라우저·Next.js·HTTP, 원격 CI 실제 job steps. 원격 실행 성공이 확인되지 않은 새 HEAD는 `VALIDATION_HOLD`.
- 과거 PR #138~#147의 실행 근거를 새 HEAD의 성공으로 전용하지 않는다. 기존 코드·shapes·원본 입력·과거 검증 JSON을 변경하지 않는다.
- 실제 사람 승인 미부여·권리 UNKNOWN·의미/공식 매핑 미승인·`canonicalApproval=HOLD`·`publicationDecision=HOLD`·`publishable=false`·canonical/learner Evidence 쓰기 0 유지. main 병합/운영 배포/공개 없음.

## 의존성 없는 입력 사전검사 — 2026-10-29 후속

실행 환경에 `pySHACL`이 없어도 **소스 무결성/Windows 줄바꿈 문제를 독립 진단**할 수 있도록 `scripts/editorial_rdf_source_preflight.py`를 추가한다. 이 명령은 표준 라이브러리와 기존 Git CLI만 이용하며 네트워크·DB·파일 쓰기·승인 상태 전이를 수행하지 않는다.

```powershell
# 반드시 전체 PR #148 작업 트리의 저장소 루트에서 실행
python scripts/editorial_rdf_source_preflight.py
python -m unittest discover -s tests -p test_editorial_rdf_source_preflight.py -v
```

- `inputs.json`의 고정 SHA-256 및 `supplemental-inputs.json`의 고정 SHA-256, source HEAD, 입력 파일의 원본 SHA-256·Git blob SHA-1·Git index mode를 서로 대조한다. 기본 20행 + 보충 4행의 총 **24개 pin 기록**을 검사하며, 중복 입력은 같은 pin인지 확인한다. 이 과정은 기존 RDF 생성기의 원본 검사를 **대체하지 않으며** 기존 생성기를 느슨하게 변경하지 않는다.
- 실제 변경 바이트(CRLF 변환 포함)·누락 파일·manifest 변경·Git mode 불일치·JSON 중복 키·경로 이탈·부분 checkout을 각 오류로 구분한다. Windows에서도 Git index mode를 기준으로 검사하되, 이것을 POSIX 실파일 executable bit 검사나 SHACL 검사로 주장하지 않는다.
- GitHub PR #148 HEAD `90b87c8cfc943aa3243cb822cfce315de98d121e`에서 API로 조회한 Git tree(1449 항목, truncated=false) 기준, manifest 두 개가 선언한 **24/24 Git blob/mode 일치**를 읽기 전용으로 확인했다. 이는 **원격 Git 트리 검증**이며 현 로컬 부분 작업본에서 위 CLI가 성공 실행됐다는 뜻이 아니다.
- 로컬 격리 합성 회귀 **8/8 PASS**, Python 구문 검사 PASS. 현재 로컬에는 전체 Git checkout이 없어 직접 사전검사 실행은 명시적으로 `FULL_GIT_CHECKOUT_REQUIRED` / exit 1을 반환했다. 기존 탐색/미리보기 합성 회귀 24/24 PASS 기록은 별도 보존.
- 전체 실제 RDF 파싱·pySHACL Core/SPARQL·JOIN 결합·HTML 생성의 신규 전체 PASS는 여전히 **NOT_RUN / ENVIRONMENT_UNAVAILABLE**. 권리 UNKNOWN·승인 미부여·publication HOLD·canonical/learner 쓰기 0 유지. 무결성 검사 PASS는 승인·공개 허가가 아니다.

새 CI는 RDF 엔진 설치 **전에** 위 8개 회귀와 소스 사전검사를 수행하고, 그 다음 기존 pin된 엔진 설치·RDF 검증·HTML 생성으로 진입한다. 원격 runner에서 실제 명령이 실행되지 않으면 모두 `NOT_RUN`으로 기록한다.

## Windows 경로 결함 수정 — 2026-10-29 (PR #148)

사용자 제공 Windows PowerShell 실행 로그(기존 HEAD `371af107`, Python 3.14)에서 전체 Git checkout과 해당 스크립트 확인은 성공했으나, `editorial_rdf_source_preflight.py`가 `INVALID_SOURCE_PATH`로 종료되었다. 단위검사는 8건 중 3건 OK, 4건 FAIL, 1건 ERROR였다. **이 실행을 PASS로 취급하지 않는다.**

원인: `relative = str(PROFILE / manifest_name)`가 Windows에서 `ontology\\editorial-rdf-v1\\inputs.json`처럼 내부 백슬래시 경로를 생성하는 반면, `resolve_file()`은 *입력 manifest 경로를 POSIX 형태로 제한*하므로 정상적인 내부 파일조차 거부했다. 이는 원본 데이터 변조가 아니라 사전검사 자체의 이식성 결함이다.

수정: 내부에서 생성하는 manifest 위치만 `(PROFILE / manifest_name).as_posix()`로 표준화했다. 외부 manifest가 임의 백슬래시·상위 디렉터리 경로를 제출하는 것은 기존처럼 거부한다. 신규 `PureWindowsPath` 회귀를 추가해 Linux에서도 Windows 내부 경로 생성을 모사한다. 임시 Git 테스트 저장소에 `core.autocrlf=false`를 설정해 fixture staging 시 불필요한 CRLF 경고를 막으며, 실제 사용자 저장소의 전역 Git 설정은 변경하지 않는다.

검증 경계: Linux 환경에서 `PureWindowsPath`의 기존 백슬래시 생성과 수정 후 POSIX 출력 차이를 독립 재현했다. GitHub HEAD에서 수정 파일 2개의 변경 범위 확인. **새 HEAD의 Windows Python 3.14 전체 사전검사 및 9개 단위회귀는 사용자 환경에서 재실행하기 전까지 NOT_RUN**이다. 과거 로컬 8/8 기록은 기존 Linux/격리 환경의 성공 이력이며 이 Windows 실측 실패를 덮지 않는다. SHACL·운영 공개·권리·Canonical Authority는 계속 HOLD/NOT_RUN.
