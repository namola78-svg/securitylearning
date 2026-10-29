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
