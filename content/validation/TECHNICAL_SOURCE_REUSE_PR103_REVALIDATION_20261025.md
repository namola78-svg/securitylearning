# PR #103 고정 입력의 기술 출처 7쌍 독립 재검토 후보

2026-10-25 Asia/Seoul. 대상은 PR #103의 고정 HEAD
`64f909f440fe2659f18ad149f9bd56e058c648e5`다. PR #98의 과거 검토를 새 입력의
승인으로 승계하지 않는다. 이 후보의 PASS 범위는 편집 참고 연결의 정합성뿐이다.

## 16개 입력 전수 대조

원형 #98 HEAD `6fdca27cd6a623f5c7cde305db39685246a062dc`의 검토표가 고정한
16개 파일을 Git blob SHA와 SHA-256 모두로 대조했다. **동일 14개, 변경 2개**다.
16행 전체 핀과 C04 의미 해시, 함수 AST 대조는
[`evidence/pr103-source-reuse/input-comparison.json`](evidence/pr103-source-reuse/input-comparison.json)에 있다.

| 변경 파일 | 기존 blob | #103 blob | 영향 |
| --- | --- | --- | --- |
| C04 module.json | `35adcf6804010ef1e44203a77e6fa5cced6b8713` | `bf8d9f3a975d4de08f5d516f68062e2292975d2c` | 학습 사례·자산·개정 메타데이터 변경 |
| scripts/content_integrity.py | `eaa8629b1463efadc771da10c0311f2586e08e97` | `87448a89ddd3fd8516a4629d3c531e59f8599647` | 정의·자산 연결·Markdown 구조 검사 변경 |

동일 14개는 C02/C03/C05/C06/C07 module.json 5개, C02–C07 snapshot 6개,
integration_contract_validation.py, editorial-integrity.schema.json, ontology-catalog.json이다.
6개 모듈 안의 역사 7행·SYNC 7행과 snapshot 6개의 원형은 보존됐다.

C04 revision은 draft-3에서 draft-4가 됐으며 최상위 변경 필드는
`assetReviewRecords`, `files`, `itemIdentityCase`, `revision`, `validationLimits`다.
`technicalSources`, `officialSourceRecords`, `conceptBinding`의 JSON 값과 의미 해시는 같다.
따라서 C04 전체 해시 변경을 출처 기록 변경이나 원문 동일성 입증으로 해석하지 않는다.
새 사례의 교육 정확성·개별 출처 충분성까지 이 연결표로 검증하지 않는다.

## 검사기 변경과 평가 경계

기존 #98 핀은 변경된 검사기를 거부하는 것이 정상이다. 원래 명령과 새 프로필 명령의
기본 pr97 선택 모두 #103에서 두 경로에 대해 REVIEW_INPUT_CHANGED로 실패한다.
자동 탐지·핀 재작성·자동 fallback 경로는 추가하지 않았다.

검사기의 추가 함수는 `Checker.definition_coverage`, `Checker.linked_shared_definitions`,
`mask_fenced_code`다. 변경 함수는 `Checker.__init__`, `Checker.module`, `Checker.run`,
`anchors`, `anchor_section`, `markdown_links`다. 삭제 함수는 없다.

- 정의 검사는 선택된 Lesson 선언과 실제 모듈 소유 정의를 대조하며 공유 실습의 소유를 분리한다.
- 자산 검사는 유효한 파일·snapshot 참조 외에도 역할별 파일과 블록 앵커의 대응을 검사한다.
- Markdown 구조 검사는 코드 fence 속 예시를 실제 앵커·링크로 오인하지 않도록 한다. 답안 본문의 원문 검사는 별도 보존한다.

직접 재사용하는 `strict_json`, `semantic_hash`, `pointer`, `Checker.structure`,
`Checker.unique`, `Checker.technical_source`, `Checker.source_ref`의 AST는 같다.
이는 전체 검사기의 의미 동등성 증명이 아니다. 생성자의 새 계수, module/run의 강화된
검사 호출과 Markdown 해석 변경이 있으므로 전체 편집 게이트와 기존 회귀도 새로 실행한다.
새 연결 검토기는 실제 #103 content_integrity를 import하며 구버전 검사기를 대신 실행하지 않는다.

## 독립 후보와 원형 보존

- 새 검토표: `review/technical-source-reuse-pr103-20261025.json`.
- 새 명령: `scripts/technical_source_reuse_profiles.py --profile pr103`.
- 새 회귀: `tests/test_technical_source_reuse_pr103.py`, `tests/test_technical_source_reuse_pr103_profiles.py`.
- 원형 #98 검토표·안내·명령 세 파일을 바이트 그대로 추가 보존한다. #98 PR/검토표/기록 자체는 변경하지 않는다.

기존에 보존된 미제출 #101 프로필 구현 패키지
`SecurityLearning-PR101-Explicit-Source-Profiles-Implementation-20261025.zip`을 재사용했다.
새 명령 파일로 분리하고 프로필을 pr97/pr103으로 한정했다. 새 pr103은 고정 HEAD와 두 입력
핀의 허용된 정확한 값을 코드에 고정한다. 나머지 14핀·7쌍 전체(설명 포함)는 원형 검토표와
같아야 한다. 원형 검토표 SHA-256
`b359d91b9648ae5e9e0df78b113a0d6b396525c688ba461b84aceb5cfe340b98`과
당시 base/HEAD를 별도 priorReview로 결속한다. 런타임에서 새 핀을 계산해 승인하는 기능은 없다.

원형 검사기의 기본 명령은 보존하며, 새 명령의 기본 pr97도 실패를 유지한다.
pr103은 명시적으로 선택해야 한다. pr103 선택도 검토 승인·적용을 뜻하지 않는다.
후속 원고가 다시 바뀌면 이 프로필도 실패하며 별도 검토가 필요하다.

## 재현과 회귀 범위

기존 저장소의 CPython 3.12 hash lock과 일치하는 캐시 wheel 6개만 사용한다.
새 의존성·네트워크 원문 취득·snapshot 생성·제품 예제 실행은 없다.

```bash
python -B scripts/technical_source_reuse_review.py
# #103에서는 exit 1: C04 모듈과 검사기의 입력 불일치
python -B scripts/technical_source_reuse_profiles.py
# 기본 pr97: 역시 exit 1, 자동 fallback 없음
python -B scripts/technical_source_reuse_profiles.py --profile pr103
# 7쌍 편집 연결 정합성만 평가
python -B -m unittest discover -s tests -p 'test_*.py' -v
python -B scripts/editorial_validation.py
```

새 62회귀는 기존 38개 검토 시나리오의 #103 명시 실행, 프로필 경계 16개,
C04/검사기 변경과 재핀·권리/출처 변조·원형 명령 보존 8개다.
기존 #103의 573개 테스트 파일은 변경하지 않는다.
별도 #98 16입력 대조군에서는 원래 38개 테스트 파일과 원래 명령을 변경 없이 실행한다.
이 대조군 38개와 중간 집중 실행은 전체 고유 회귀 수에 중복 합산하지 않는다.
전체 635개는 실제 완료 로그·ID 집합으로 대조하며 원시 로그를 보존한다.

| 이번 실행 | 결과 |
| --- | --- |
| 전체 Python 회귀 | 635/635 PASS, skip 0 (기존 573 + 새 62) |
| 4묶음 | 159/159/159/158개, 각각 exit 0 |
| 필수 편집 검사 | 5/5 PASS |
| 정식 Draft202012 엔진 | 71문서 PASS, 기존 hash lock 6의존성 |
| #103 명시 후보 | 7쌍/기존14행/로컬7참조/역사HOLD7건, 오류0 |
| 원형 #98 38개 대조군 | 38/38 PASS, 고유635개에 합산하지 않음 |
| 원형 명령/기본 프로필을 #103에서 실행 | 모두 예상한 exit1, 두 입력 REVIEW_INPUT_CHANGED |
| 소스·검토 입력 전후 | 변경0 |
| 제품·브라우저·인증/HTTP·운영 DB | NOT_RUN |

4묶음 실측 소요는 142.161/141.469/118.985/126.629초다.
분할 병렬 로컬 실행을 기존 원격 5분 job의 전체 설치·단일 회귀 완료 근거로 사용하지 않는다.
중간 프로필 집중 실행에서 원형 명령 보존 테스트의 예상 SHA 상수가 잘못돼 1건 실패했고,
실제 원격 blob에서 확인한 SHA로 바로잡았다. 검사기/원형 파일을 변경하지 않았으며
위 635개 최종 실행에서 이 회귀도 통과했다. 과거 실패를 최종 PASS로 덮어쓰지 않는다.

원시 실행 결과: [`evidence/pr103-source-reuse/validation-summary.json`](evidence/pr103-source-reuse/validation-summary.json).
입력 전후 지문: [`evidence/pr103-source-reuse/input-stability.json`](evidence/pr103-source-reuse/input-stability.json).
이번 소스 검증에 필요한 원격 blob 343개를 확보해 모두 SHA 대조했다.
#103 전체 755파일을 로컬에 복원했다고 주장하지 않는다. 제출 tree는 부모 전체를 보존하는 방식으로 구성한다.

## 계속 유지되는 HOLD

7쌍은 기존 출처 14행의 편집 참고 연결이며 새 기술 출처 7건으로 더하지 않는다.
TechnicalReference 엔티티 캡처는 NASA/NIST 원문 본문 캡처가 아니다.
역사적 미캡처 7건은 HOLD·snapshotValidation=NOT_RUN, 원문/게시 판 동일성 UNPROVEN,
권리 UNKNOWN, 공식 매핑·전문가·운영 공개 HOLD, publishable=false다.
PROPOSED_NOT_APPLIED·recordReplacementAllowed=false를 유지한다.

기존 목표 차이 9건·C14/C15 과거 실행 표기 검토 2건·사람 판정 0건도 바꾸지 않는다.
설명 문장의 의미 판단은 NOT_ASSESSED다. 해시는 진위·독립 서명이나 권리 승인이 아니다.
전후 관측은 원자적 snapshot·파일 잠금·관측되지 않은 ABA 변경 검출을 보장하지 않는다.
원형 검토표와 검사 코드를 함께 바꾸는 공격을 독립적으로 차단한다고 주장하지 않는다.

원격 CI와 제품/브라우저·인증/HTTP·운영 DB 검증은 로컬 정합성 결과와 별도다.
새 Draft 제출 뒤 실제 run/job/runner/steps를 PR 본문에 기록한다. 병합·배포·승인·공개,
기존 PR 수정·CI 재실행·runner/결제/필수 검사 설정 변경은 이 작업에 포함하지 않는다.
