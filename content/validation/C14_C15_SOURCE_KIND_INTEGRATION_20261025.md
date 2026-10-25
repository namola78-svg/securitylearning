# C14·C15 분류 대장과 기존 출처 종류 검사의 통합

2026-10-25 KST. 기준은 [Draft PR83](https://github.com/namola78-svg/securitylearning/pull/83)의 고정 HEAD `06bc9164bcd6cc418e5e220404e65b8d092469c8`다. [Draft PR82](https://github.com/namola78-svg/securitylearning/pull/82) HEAD `a8e7e68c7c7446b55c45fb7149e2406158b27cb0`에 이미 있는 검증기2개와 회귀10개를 그대로 재사용한다. 원고·검증 알고리즘을 중복 작성하지 않았다.

## 연결한 기존 변경

| 재사용 파일 | PR82의 Git blob |
| --- | --- |
| `scripts/content_integrity.py` | `a5e28ec0dc7bcfac5092208404fd5c8d01820129` |
| `scripts/shared_case_integrity.py` | `d5858a4d8acc47bd5d8c87d14079fb5107a17f63` |
| `tests/test_source_kind_integrity.py` | `d333fe00028e2f96b02a8b3ee914f73ee2c5117a` |

세 파일은 원격 고정 blob과 바이트가 같다. [PR82 규칙·당시 결과](https://github.com/namola78-svg/securitylearning/blob/a8e7e68c7c7446b55c45fb7149e2406158b27cb0/content/validation/SOURCE_KIND_VALIDATION_20261025.md)는 원래 입력의 역사이며 그 204개 테스트 결과를 이번 결과로 사용하지 않는다. PR80의 C02/C03 검토 대장이나 PR81 학습 안내는 가져오지 않았다. main과 선행 PR을 병합하거나 수정하지 않는다.

안정 ID namespace·고정 출처 kind와 편집 역할의 일치를 기존 공통 검사에 적용한다. 목표를 Question 출처로 바꾸고 ID·포인터·해시를 함께 맞춰도 목표 역할의 기대 종류와 다르면 거부한다. Lesson/LearningObjective/ContentBlock/Question/Flashcard/PracticalExercise/TechnicalReference의 기존7종만 지원한다. 파일 자산의 포장 종류와 원천 종류를 무조건 같게 만들지 않으므로 ContentBlock에서 파생한 runner·fixture의 기존 구조도 보존한다.

기존 [C14·C15 분류 대장](review/security-annotations.md)의 선택 원천107레코드·89개 고유 엔티티 비교·JSON/Markdown·null 사람 판단은 그대로다. 이 대장을 재생성하거나 원고의 v13 snapshot을 새 판으로 바꾸지 않았다. 교재나 공식 PDF의 새 취득도 없다.

## 현재 입력의 실제 로컬 결과

| 검사 | 결과 |
| --- | --- |
| 전체 Python 회귀 | **201/201 PASS, skip0** |
| 구성 | 부모 PR83의191개 + PR82 기존 종류/역할10개 |
| 정식 Draft202012 엔진 | **기존 JSON67문서 PASS** |
| 모듈 편집 검사 | **17모듈·837자산 PASS**, 오류0 |
| 공유 사례 별도 검사 | **1사례·11자산·1실습 PASS** |
| C14·C15 분류 대장 | **107선택 레코드 PASS**, 사람 판정0 |
| 기존 목표 표현 차이 / 원천 실행 표기 | **9건 / 2건 HOLD** |
| C14·C15 격리 변조 프로브 | **4건 모두 거부**, 해시 오류0 |
| 새 학습 예제 실행·제품/브라우저·실제 인증/HTTP/운영 DB | **NOT_RUN** |

CPython3.12/Linux x86_64의 기존 해시 잠금 환경으로 실행했다. 정식67문서는 module17/practice17/snapshot29/공유4다. 별도 분류 JSON의 검사는 재생성·결속 검사이며 승인된 runtime DTO나 새 정식 schema가 아니다. 학습 예제 호출 수나 기존 공유 실습을 검사 수에 합산하지 않는다.

## 종류·역할 위장 대조

C14와 C15 각각의 임시 전체 콘텐츠 복사본에서 첫 학습목표를 변조했다. PR82의 기존 `synchronize_capture_hashes`를 재사용해 모든 영향받은 엔티티·snapshot·참조 해시를 동기화했다. 고정 입력과 대장은 쓰지 않았고 임시 폴더를 제거했다.

| 대상 | 변조 | 정식 구조 | 편집 교차 검사 | 분류 대장 |
| --- | --- | --- | --- | --- |
| C14 | kind를 Question으로 변경하고 해시 갱신 | PASS | 종류·역할 오류로 FAIL | FAIL |
| C14 | ID namespace·kind·포인터·해시를 함께 Question으로 변경 | PASS | 역할 오류만으로 FAIL | FAIL |
| C15 | kind를 Question으로 변경하고 해시 갱신 | PASS | 종류·역할 오류로 FAIL | FAIL |
| C15 | ID namespace·kind·포인터·해시를 함께 Question으로 변경 | PASS | 역할 오류만으로 FAIL | FAIL |

네 경우 모두 `HASH_MISMATCH` 오류0이며 `SOURCE_ROLE_KIND_MISMATCH`로 거부됐다. ID namespace가 그대로인 두 경우에는 `SOURCE_ENTITY_KIND_MISMATCH`도 검출했다. 이것은 구조가 맞는 것과 편집 역할이 맞는 것을 구분하는 대조이며 정식 schema 엔진의 실행 실패나 실제 원고 결함을 뜻하지 않는다. 프로브4건은 회귀201개와 별도로 기록한다.

## 보존과 재현

원고194개 파일, 그중 C14/C15의23개 파일·문항/해설·루브릭·배점·편집 ID·원천 snapshot·실행 영수증·선택 분류3개 파일과 기존 검사20개는 부모 Git blob 그대로다. C14 설계 활동과 C15 입력 통제를 구분하고, 인가·SQL 매개변수화·출력 인코딩을 같은 통제로 바꾸지 않는다. PR31 draft-1 정의와 C14 M14/M24/M31/M37, C15 M15/M25의 PROPOSED/UNRESOLVED/HOLD 및 공식 판·근거 위치를 유지한다.

```bash
python3 scripts/content_integrity.py
python3 scripts/security_annotation_review.py --check
python3 -m unittest discover -s tests -p 'test_source_kind_integrity.py' -v
# 기존 hash lock을 설치한 CPython3.12/Linux x86_64 환경
python scripts/content_schema_validation.py
python -m unittest discover -s tests -p 'test_*.py' -v
```

- [현재 정식 엔진/편집 검사](evidence/security-source-kind-integration/full-schema-result.json)
- [현재 분류 대장 검사](evidence/security-source-kind-integration/review-result.json)
- [201개 원시 회귀 로그](evidence/security-source-kind-integration/python-tests.txt)
- [C14·C15 격리 변조4건](evidence/security-source-kind-integration/security-kind-probes.json)
- [입력·재사용·보존 영수증](evidence/security-source-kind-integration/verification-receipt.json)

편집 CI에는 기존 stdlib/전체 발견 규칙으로10개 검사가 실행되도록 해당 테스트 경로 trigger만 추가했다. 기존 제품 workflow·runner/필수 검사·결제 설정은 보존한다. 새 제출 HEAD의 실제 run/job/runner/steps 결과는 PR 본문에 별도로 기록하며 로컬 PASS를 원격 PASS로 표시하지 않는다.

**전문가·저작권/허가·정식 온톨로지/공식 매핑·운영 공개 HOLD, rights UNKNOWN, publishable=false.** 의미·교육 효과·공식 범위·원천 실행 표기2건·목표 차이9건을 사람 검토 없이 승인하지 않는다. canonical 관계·사람 판단/허가·learner evidence·앱/API/운영 DB·배포 쓰기는 없다.
