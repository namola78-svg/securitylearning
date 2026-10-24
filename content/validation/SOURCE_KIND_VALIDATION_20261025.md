# 고정 출처 종류와 편집 역할의 일치 검사

기준은 #80 HEAD `f19b1b495b016d25b8c0bd2c539cb4038771c52c`다. 기존 공통 검사와 PR #80의 미승인 검토 대장을 재사용한다. 이번 보강은 원고나 편집 ID를 수정하지 않는다.

## 재현한 공백

임시 C12 복사본에서 학습목표 출처의 `kind`를 `LearningObjective`에서 `Question`으로 바꾸고 엔티티 해시·snapshot 배열 해시·참조 해시를 함께 갱신했을 때 기존 검사는 PASS였다. `evidence/source-kind/before-gap-probe.json`에 당시 결과를 보존했다. 해시 일치만으로 출처의 편집 종류와 참조 역할이 일치한다고 판단할 수 없다.

## 공통 규칙

| 안정 ID namespace | 고정 출처 kind | 이 종류를 요구하는 편집 역할 |
| --- | --- | --- |
| editorial:lesson:* | Lesson | 엔티티 단위 integratedSource, LESSON 자산 |
| editorial:objective:* | LearningObjective | learningObjectives |
| editorial:block:* | ContentBlock | contentBlocks, B숫자 자산 |
| editorial:question:* | Question | questions, Q숫자 및 그 EXPLANATION 자산 |
| editorial:flashcard:* | Flashcard | FC숫자 자산 |
| editorial:practice:* | PracticalExercise | exercises, EX숫자 및 그 EXPLANATION 자산 |
| editorial:reference:* | TechnicalReference | 엔티티 참조가 있는 technicalSources |

`Checker.source_kind`를 통해 ID namespace와 captured kind를 대조한다. `source_ref`에 전달한 기대 종류는 실제 참조 대상의 종류와도 일치해야 한다. 이전/현재/복수 참조를 모두 검사한다. snapshot의 모든 엔티티를 검사하므로 아직 참조되지 않은 잘못된 종류도 거부한다. 공유 사례도 같은 함수를 사용하며 기존 공유 역할 검사는 유지한다.

`practical_exercise`로 포장된 runner·테스트 데이터 파일이 ContentBlock 출처를 갖는 기존 구조는 보존한다. 파일 포장용 자산의 kind를 원천 엔티티 kind와 일률적으로 같게 만들지 않는다. EX/Q/FC/B/LESSON처럼 역할이 명시된 자산에만 그 기대 종류를 적용하고, 다른 자산은 ID namespace와 원천 kind의 일치를 검사한다.

- `SOURCE_ENTITY_KIND_MISMATCH`: 알 수 없거나 잘못된 ID namespace, 누락/알 수 없는 kind, namespace와 kind 불일치.
- `SOURCE_ROLE_KIND_MISMATCH`: 유효한 다른 종류의 출처를 해당 편집 역할에 연결하거나 ID·kind·포인터·해시를 함께 바꿔 역할을 위장한 경우.

이는 현재 저장소의 7종 편집 엔티티 계약이다. 미취득 version15 분류/목표/맥락의 별도 컬렉션을 가져오거나 승인하지 않는다. 향후 다른 종류를 도입하려면 계약 변경과 별도 검토가 필요하다. 해시는 독립 서명이 아니며 검사 코드와 기준까지 함께 고치는 변경의 승인 여부를 보증하지 않는다. 의미 동등성·교육 정확성·권리·전문가 판단도 보증하지 않는다.

## 로컬 결과와 재현

```bash
python3 scripts/content_integrity.py
python3 scripts/editorial_review_handoff.py --check
python3 -m unittest discover -s tests -p 'test_source_kind_integrity.py' -v
python scripts/content_schema_validation.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

정식 엔진 두 명령은 기존 hash lock으로 설치한 CPython3.12/Linux x86_64 환경에서 실행한다. stdlib 검사와 정식 엔진 실행은 별개다. 원격 CI 관찰은 새 Draft PR 본문에 별도로 기록한다.

새 회귀는 정상 7종, 잘못된/누락 종류·namespace, 역할이 다른 유효 출처, 해시 동시 갱신 변조, ID까지 일관되게 바꾼 변조, 미참조 snapshot 및 공유 사례를 포함한다. 실제 입력을 수정하거나 네트워크·학습 예제를 실행하지 않는다. 원시 로그와 변경 전/후 프로브는 `evidence/source-kind/`에 있다.

초기 회귀 작성 중 ID 재연결 fixture가 다른 엔티티의 objectiveIds 변경에 따른 해시를 갱신하지 않아 1건 실패했다. 해당 실패를 보존하고 fixture에서 모든 변경 엔티티 해시를 갱신했다. 최종 검사는 해시 오류 없이 역할 종류 오류만으로 거부되는지 확인한다. 제품 규칙을 완화하지 않았다.

기존 원고194파일·편집 ID·67개 정식 엔진 입력·JSON/Markdown 검토 대장을 보존한다. C02/C03 9건은 계속 REVIEW_HOLD이며 사람 판정0, 매핑 PROPOSED/UNRESOLVED·권리 UNKNOWN·공개 HOLD·publishable=false다. 앱/API/운영 DB 연결·전문가/권리 승인·신규 외부 출처 취득·콘텐츠 공개를 수행하지 않는다.

## 작업 중 추가된 #81과의 격리 호환 확인

#81 HEAD `bfe31a351ff889c28e7ba35f9c4ace7cbee2b2a4`는 C02 학습 안내와 sidecar를 추가한 별도 #78 기반 Draft다. 변경14파일을 고정 HEAD에서 받아 Git blob SHA를 대조한 임시 복사본에 이번 검증기만 적용했다. 공통 검사17모듈/840자산, 공유11자산, 기존 정식 엔진67문서는 PASS였다. 이것은 #81 학습 안내 전용 QA나 전체204개 회귀를 그 입력에서 실행했다는 주장이 아니다. 안내 sidecar JSON은 정식 콘텐츠 schema의 대상이 아니다.

#81 입력으로 기존 #80 대장을 확인하면 예상대로 `REVIEW_PACKET_CONTENT_OR_INPUT_MISMATCH`로 FAIL한다. 임시 대장을 재생성하면 9건 HOLD/사람 판정0으로 PASS한다. 임시 대장은 게시하지 않았다. 따라서 향후 #81과 통합할 때 검토 대장의 입력 해시·내용을 새 기준으로 재생성하고 검토해야 한다. 이번 Draft의 고정 기준은 #80이며 #79/#81을 병합하거나 그 원고를 바꾸지 않는다. 결과는 `evidence/source-kind/pr81-compatibility-probe.json`에 있다.
