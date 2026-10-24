# 출처 종류 보강 — 실제 로컬 검증

고정 부모 #80 `f19b1b495b016d25b8c0bd2c539cb4038771c52c`, 2026-10-25 KST.

| 검사 | 결과 | 원시 기록 |
| --- | --- | --- |
| 기존 공백 프로브, 임시 복사본 | 학습목표 kind 변조+해시 동시 갱신을 PASS한 사실 확인 | before-gap-probe.json |
| 변경 후 프로브 2종 | kind 변조, ID까지 일관되게 재연결한 변조 모두 FAIL. 해시 오류0 | after-gap-probes.json |
| 새 회귀 | **10/10 PASS** | targeted-regressions.txt |
| 전체 회귀, 정식 엔진 환경 | **204/204 PASS, skip0** | full-regressions.txt |
| 실제 공통 편집 검사 | **17모듈/837자산 PASS**, 공유1사례/11자산/1실습 별도 PASS | editorial-result.json |
| 실제 정식 Draft202012 엔진 | **JSON67문서 PASS** | full-schema-result.json |
| #80 검토 대장 | **PASS, 9건 HOLD, 사람 판정0** | handoff-result.json |
| 원고와 기존 자료 | **원고194파일 포함295개 로컬 부모 파일 동일**, 코드2·workflow1만 수정 | source-preservation.json |

`initial-regression-fixture-failure.txt`의 초기10건 중1건 실패를 삭제하지 않았다. ID를 일관되게 바꾸는 fixture가 다른 captured entity 내부의 objectiveIds까지 바꾼 뒤 그 엔티티 해시를 갱신하지 않은 것이 원인이었다. 최종 fixture는 변경한 모든 엔티티의 해시를 갱신하며 검증 규칙은 완화하지 않았다. 최종 두 프로브는 정식 구조 엔진이 PASS해도 교차 역할 검사에서 FAIL한다. 구조 엔진의 PASS가 전체 편집 정합성 PASS를 대신하지 않는다는 의미다.

전체 회귀와 정식 엔진은 기존 6종 wheel hash lock으로 설치한 CPython3.12/Linux x86_64 환경에서 실행했다. 정식 문서67은 module17/practice17/snapshot29/공유4이며 schema 자체는 이번에 바꾸지 않았다. workflow YAML은 기본 Python의 PyYAML6.0.3으로 파싱해 두 job 구성을 확인했다. 새 테스트 이름은 기존 stdlib `test_*integrity.py`와 전체 `test_*.py` 양쪽에 포함되며 path trigger도 추가했다.

원격 job/runner/steps 관찰은 제출 HEAD의 PR 본문에 별도로 기록한다. 로컬 PASS를 원격 PASS로 표시하지 않는다. 학습 예제/제품/브라우저/앱/API/운영 DB·전문가/권리 승인·공개는 NOT_RUN/HOLD, rights UNKNOWN·publishable=false다.

작업 중 추가된 #81 고정 HEAD의 변경14개 Git blob을 확인한 별도 임시 복사본에서도 이번 공통 검사17모듈/840자산·공유11자산·정식67문서가 PASS했다. #80 검토 대장은 그 변경 입력을 FAIL로 탐지하며 새 임시 대장은 9건 HOLD로 PASS했다. `pr81-compatibility-probe.json`과 `pr81-input-blobs.json`에 범위를 기록했다. #81을 병합하거나 대장을 게시하지 않았고 #81 안내 전용 QA/전체204회귀를 그 입력에서 새 실행한 것으로 표시하지 않는다.
