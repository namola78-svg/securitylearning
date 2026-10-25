# TD07 보고서 워크북 — 범위와 읽기 순서

[학습자 워크북](workbook.ko.md) · [빈칸·편집 예시·추적 데이터](worksheet.json) · [schema](worksheet.schema.json) · [고정 입력](source-pins.json)

기존 [TD07-EX1](../practice.ko.json)에는 과제와 판독 기준이 있지만 바로 작성할 빈 보고서와 완성 예시가 없었다. 이 자료는 PR #128의 원고·목표·문항·실습 ID와 기존 합성 receipt를 재사용하는 보고서 작성 보조 자료다. TA07의 별도 워크북 PR #126과 같은 학습 순서(빈칸 → 편집 예시 → 근거·범위 대조)를 사용하되 해당 병렬 PR을 병합하거나 그 파일을 필수 입력으로 만들지 않았다.

1. 기존 본문과 `.pdf` / 정확한 정수 / 1~1048576 포함 계약을 읽는다.
2. 목표 2개의 설명 칸과 기존 문항 2개의 답안 칸을 먼저 작성한다. Q1은 두 목표에 연결되고 Q2는 첫 목표에 연결된다. 연결 사용 횟수를 새 문항 수로 세지 않는다.
3. P1~P4의 예측과 자신의 관찰을 기록한다. 빈칸은 JSON에서 null이며 기존 합성 기록으로 자동 채우지 않는다.
4. 대조용 편집 예시에서 원형 AUTHOR_EXPECTATION_NOT_EXECUTED와 기존 별도 메타데이터 모델의 ALLOW/REJECT·사유를 비교한다.
5. 최종 보고서 7개 항목을 작성한 뒤 완성 예시와 자기 점검을 읽는다.

모든 허용/거절 사례에서 실제 파일 안전성과 업로드 권한은 NOT_EVALUATED다. P1은 안전한 PDF/업로드 허가가 아니고 P2 크기 거절은 악성 판정이 아니다. `.pdf`나 MIME 표기를 파일 내용으로 취급하지 않는다. TA07의 문서 read 인가, C15/CAP의 역사적 실행은 TD07 업로드 인가 증거가 아니다. 후속 바이트·권한·저장/다운로드 계획은 NOT_RUN으로 둔다.

**학습자 답안·목표 설명·예측·관찰·최종 보고서·자기 점검 칸은 전부 null**, learnerState/learnerCompletion=NOT_OBSERVED, score=null, scored=false, automaticGrading=false다. 편집 예시는 사람의 답안·점수·수료·전문가 판정이 아니다.

새 작성 보조 설명과 보고서 예시를 추가했다. **새 독립 원고/패키지/문항 ID/온톨로지 그래프 엔티티는 0**이다. 기존 TD07 24엔티티/90관계·전체 7패키지/250엔티티/816관계·26목표 경로·전체 완성 과정0과 V6/V7 색인·원형·receipt·schema·검증기를 그대로 보존한다. SW는 `prog:sw_weakness_diagnostician` / `program`이며 공식 매핑/canonical 승인/전문가/권리 승인/운영 공개 HOLD, 권리 UNKNOWN·publishable=false다.

워크북 검증기는 새 모델을 import하거나 subprocess로 실행하지 않고 기존 receipt를 읽는다. 별도로 실행한 기존 TD07 회귀·검증기는 기존 합성 메타데이터 모델을 재대조하며, 이를 워크북 검증기의 교육 실행 0과 구분한다. 기존 receipt를 덮어쓰거나 고유 사례 수를 추가하지 않는다. 실제 업로드·파일 내용·업로드 권한·HTTP/운영 DB·저장/다운로드·학습자 수행은 이번 후속에서 NOT_RUN/NOT_OBSERVED다. 원본 교재 논리 포인터와 source-values.json의 실제 `/records/...` 포인터를 함께 기록한다.

[로컬 검증 결과](validation.json) · [회귀 로그](unittest.log) · [추가 확인](local-checks.json)

| 이번 로컬 검증 | 실제 결과 |
| --- | --- |
| 새 워크북 회귀 | 22/22 PASS, skip 0 |
| 독립 schema 오류 변형 | 승인·권리·program 분류·학습자 보고서 조작 7종 거부. 위 22개 회귀 안의 subTest |
| 새 Draft202012 | worksheet 1문서 PASS, 외부 schema retrieval 차단 |
| 기존 TD07 회귀 | [23/23 PASS](preserved-td07-unittest.log), [기존 검증기 PASS](preserved-td07-validation.json): package/practice/flashcards 3문서·7패키지/26목표 경로·기존 16사례 재대조 |
| 읽기·추적 | 20개 부모 파일 Git blob/SHA-256 핀, 실제 JSON 포인터 18개, 로컬 링크 17개 PASS |
| 추가 확인 | Python 문법·새 workflow YAML/contents:read/5분 제한·부모 1038blob 보존 |

CPython 3.12.14와 기존 hash-locked 6개 schema 엔진 의존성을 사용했다. 새 워크북 22+보존 TD07 23=45회귀다. 기존 TA07 22·탐색 18·보존 15문서 schema·전체 콘텐츠/제품/브라우저·SHACL/RDF·실서비스 보안 시험은 이번 후속에서 NOT_RUN이다. 제출 HEAD의 원격 CI 관찰은 PR 본문에 따로 기록하며 로컬 PASS와 합산하지 않는다.

재현:

```bash
python scripts/sw_metadata_workbook.py
python -m unittest discover -s tests -p 'test_sw_metadata_workbook.py' -v
```
