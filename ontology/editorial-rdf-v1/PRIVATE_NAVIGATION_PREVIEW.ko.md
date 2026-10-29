# SecurityLearning — 비공개 RDF 학습 탐색 오프라인 미리보기

상태: **Draft / PRIVATE_CANDIDATE / 운영 공개 HOLD**. SEC-10 정책에 따라 외부 전문가 승인 대기를 비공개 개발의 선행조건으로 삼지 않는다. 공식 출처·권리·시맨틱 의미·Canonical Authority·운영 공개 심사는 별도 게이트로 유지한다.

## 사용 목적과 분리 경계

기존 `web/app/ontology/page.tsx` 및 `web/components/ontology-explorer.tsx`는 합성 DTO 기반의 공개 데모이다. 이 후보는 해당 라우트·컴포넌트·데이터·서버·배포 설정을 **변경하거나 호출하지 않는다**. 검증된 비공개 편집 RDF 메타데이터의 탐색 결과를 외부 네트워크 없는 `file://` HTML에서 살펴보기 위한 로컬 전용 화면이다.

- `editorial_rdf_navigation.py`는 기존 고정 입력 검사·SHACL·named graph 독립성·JOIN 선언 33건 비교를 성공해야 `PRIVATE_CANDIDATE` JSON을 만든다.
- `editorial_rdf_navigation_preview.py`는 그 JSON을 읽어 개념 → 직접 연결된 학습목표·자료, 학습목표 → 직접 연결된 개념·자료·단원, 문항 → 직접 해설을 HTML `details/summary`로 표현한다.
- HTML은 네트워크 요청/외부 이미지/스크립트/외부 스타일/서버 API 호출 없이 동작한다. 텍스트는 HTML escape하고 모든 내부 대상 앵커를 출력한다. CSP `default-src 'none'`, `noindex`, `no-referrer`는 오프라인 미리보기의 추가 방어이지 접근제어 수단이 아니다.
- 표시용 역방향 링크는 신규 RDF 술어·`owl:sameAs`·공식 매핑·Canonical 관계를 만들지 않는다. 별도 JOIN 선언 그래프는 비권위 메타데이터로만 남는다.
- 공개 `/ontology`, `web/public`, 서버 응답, Vercel/Cloudflare, 운영 DB, 사용자 계정, 학습자 Evidence에는 연결하지 않는다. 생성한 `.json`·`.html`을 CDN/공개 아티팩트/공유 경로에 올리지 않는다.

## 재현 (저장소 루트, 준비된 비공개 전체 checkout 필요)

기존 `ontology/editorial-rdf-v1/requirements.lock`의 해시 고정 RDF/SHACL 엔진을 별도 환경에 설치한 뒤 실행한다. 저장소 외부의 새로운 출력 파일 경로를 사용해야 하며 기존 파일을 덮어쓰지 않는다.

```bash
python scripts/editorial_rdf_navigation.py --output /tmp/sl-private-nav.json
python scripts/editorial_rdf_navigation_preview.py --input /tmp/sl-private-nav.json --output /tmp/sl-private-preview.html
python -m unittest discover -s tests -p 'test_editorial_rdf_navigation*.py' -v
```

Windows에서는 `$env:TEMP` 아래의 새 파일 경로를 지정한다. 생성된 HTML은 개인 PC에서 로컬 파일로 열고, 웹 서버에 올리지 않는다.

## 실패 시 정책

입력 `PRIVATE_CANDIDATE`·직접 관계 scope가 아니거나, 선언 참조 역할/건수가 다르거나, 하나라도 승격된 승인·권리·공개 필드가 있거나, 노드·연결 누락/중복·관계 방향·직접 색인의 원본 `directLinks` 불일치가 있으면 **출력 전에 거부**한다. 저장소 내부 경로 및 기존 출력 파일도 거부한다. UI 미리보기가 의미/권리/출처의 진위를 인증하지는 않는다.

## 이번 단계의 증거 범위

- 로컬 **합성 회귀 12/12 PASS** (기존 탐색 5 + 새 HTML 미리보기 7), Python 구문 검사 PASS. 로컬 `rdflib 7.5.0`을 사용한 한정 검사다. 제출된 두 새 소스의 Git blob SHA와 로컬 실행 파일이 일치함을 확인한다.
- **NOT_RUN**: 실제 전체 고정 입력을 재생성하는 `editorial_rdf_navigation.py`, pySHACL 0.30.1 결합 실행, Next.js/브라우저/HTTP, 원격 CI 실제 작업 단계. 이전 PR의 PASS를 새 HEAD 실행으로 표시하지 않는다.
- 사람 승인 미부여, 의미/공식 매핑 승인 HOLD, 권리 `UNKNOWN`, `canonicalApproval=HOLD`, `publicationDecision=HOLD`, `publishable=false`, canonical/learner Evidence 쓰기 0. 운영 배포·DB 변경·main 병합 없음.

## 2026-10-29 후속 결함 수정 — 현재 HEAD의 추가 검증

기존 12/12 기록은 **수정 전 HEAD의 합성 회귀**로 보존한다. 이후 실제 부정 입력에서 `questionExplanations` 색인 행을 전부 삭제하고 개수만 조정했을 때, `directLinks`에 문항→해설이 남아 있어도 HTML이 생성되는 누락 검증 결함을 재현했다. 다음 방어를 추가했다.

- concept/objective/question 색인의 대상 ID 집합이 `nodes`의 해당 kind 전체 집합과 정확히 일치해야 한다. 누락·중복·가짜 index 행은 `PREVIEW_INDEX_INCOMPLETE` 등으로 거부한다.
- 각 노드의 `sourcePath`·`sourcePointer`·소스 값 SHA-256 형식, 허용된 kind, 한국어 레이블의 비어 있지 않은 값을 확인한다. 이는 원본 SHA의 **진위 재계산**이나 의미 승인과 다르다.
- JSON 파서는 중복 키와 `NaN`/`Infinity` 같은 비표준 숫자를 거부한다. 잘못된 입력이 들어오면 **새 출력 파일을 만들지 않는다**.

실행 결과: 로컬 Python 3.13.5 / RDFLib 7.5.0에서 탐색 5건 + 오프라인 미리보기 11건 = **16/16 PASS**, `py_compile` PASS. 수정된 스크립트/테스트 Git blob과 실행본 동일성 확인. 이 결과는 **합성 입력에 대한 단위검사**만 입증하며, 전체 저장소의 원본 pin·pySHACL 0.30.1·Next.js/HTTP/브라우저·원격 CI 실제 실행은 **NOT_RUN**이다. 현재 환경은 `pyshacl` 패키지가 없고 패키지 저장소 접근도 실패하므로 RDF/SHACL PASS를 선언하지 않는다.

이 검증은 **임의의 외부 JSON에 권한을 부여하지 않는다.** 실제 후보는 원본 pin과 RDF/SHACL을 통과한 비공개 실행 결과에서만 로컬 생성해야 한다. 운영 서비스 또는 공개 `/ontology` 화면에 연결하지 않는다.
