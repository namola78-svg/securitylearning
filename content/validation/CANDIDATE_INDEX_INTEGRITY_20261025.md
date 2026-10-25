# 후보 모듈 색인의 필수성과 원고 결속

기준은 Draft #90 HEAD `ac3b50f9cc0c124766d15026ba0c08bd2e52e203`이다. 기존 `CANDIDATE_MODULE_INDEX.json`과 모듈 메타데이터의 편집 관계를 검증한다. 색인·원고·편집 ID·출처·검토 대장은 수정하지 않는다.

## 확인한 공백과 공통 규칙

이전 `Checker.run()`은 색인이 있을 때만 검사했고, 행의 metadata 경로를 집합으로 바꿔 실제 모듈 집합과 비교했다. 같은 행을 복제하면 중복이 집합에 흡수됐으며 색인 자체를 삭제하면 검사하지 않았다. 루트 권리 상태와 총계도 이 분기에서 확인하지 않았다. 임시 복사본의 행 중복·색인 삭제·rightsStatus=APPROVED·모듈 총계999가 기존 다섯 필수 검사에서 모두 PASS인 사실을 재현했다.

새 엔진이나 별도 대장을 만들지 않고 `content_integrity.Checker.candidate_index()`에서 기존 경로·JSON·권한 보호 함수를 재사용한다.

| 규칙 | 검증 기준 |
| --- | --- |
| 색인 필수 | 저장소용 `content_integrity.py`, `content_schema_validation.py` CLI와 `editorial_validation.py`의 editorial/fullSchema 호출은 require_index=True. 없으면 INDEX_REQUIRED/전체 FAIL |
| 행 중복 | candidateId·moduleId 고유, 해결한 metadata 경로 고유, 매핑 ID 전체 고유. 경로의 `..` 별칭도 중복 거부 |
| 실제 모듈 집합 | 발견한 module.json 집합과 색인 metadata 대상 집합이 같아야 함 |
| 편집 식별 | moduleId·candidateId·definitionRevision·moduleRevision·programmeId를 실제 모듈에 결속 |
| 파일 대상·바이트 | metadata·lesson·practice·answers 네 경로가 모듈 선언과 일치하고 기존 blobSha가 현재 파일의 Git blob SHA-1과 같아야 함. 경로 안전성은 기존 content 내부 경계 검사 재사용 |
| 매핑 요약 | id·sourceId·sourceLocator·mappingStage·matchKind의 순서 있는 목록을 모듈 mappingReferences의 투영과 정확히 대조. 모듈의 출제기준 sourceVersion·정의/원천 핀 검사는 기존 온톨로지 검사가 계속 담당 |
| 집계 | 실제 모듈/목표/문항/카드/모듈 실습/자산·매핑 건수로 루트 총계를 대조. 공유 실습을 모듈 실습에 중복 합산하지 않음 |
| 권리·공개·승인 | 루트 rightsStatus=UNKNOWN·publicationDecision=HOLD·publishable=false와 승인/쓰기 수0·범위/공개/병합 주장 false 필수. 각 모듈 행의 publicationDecision=HOLD·publishable=false 필수. bool과 정수도 구분. 기존 재귀 보호는 색인 내부의 존재하는 보호 필드에도 적용 |

`validate_repository()`·`Checker.run()`·`validate_full()`의 Python API는 기존 단일 모듈 회귀/부분 입력을 위해 require_index=False 기본값을 유지한다. 이 모드는 전체 저장소 목록을 검증했다는 의미가 아니다. 저장소 CLI/통합 검사는 이 선택을 명시적으로 True로 고정한다. 입력 안정성 검사는 없어진 파일을 최초 상태로 받아들일 수 있으므로 정합성 규칙인 색인 필수 검사를 대체하지 않는다.

## 검사 범위와 한계

색인은 편집 메타데이터이며 승인된 런타임 DTO가 아니다. 이번 규칙은 색인의 현재 모듈 목록·요약·보호 필드를 결속하며 모든 역사 서술/Markdown/공유·안내 요약 필드에 새 계약을 부여하지 않는다. 기존 `repositoryParent`, 과거 캡처와 실행 기록을 현재 Git HEAD/새 실행으로 바꾸지 않는다.

정식 Draft202012 엔진의 문서 범위는 기존 **71개**다. 색인의 새 규칙은 공통 교차 파일 검사이며 색인을 72번째 정식 JSON Schema 문서로 통과했다고 표시하지 않는다. 정식 엔진 문서가 모두 PASS여도 색인이 없거나 변조됐으면 전체 FAIL이다. 해당 회귀는 fullSchemaEngine=PASS/문서71, 전체 FAIL/exit1을 별도로 확인한다. 필수 엔진 자체가 없으면 NOT_RUN/exit2다.

Git blob SHA-1은 저장소의 기존 blobSha와의 일치 검사이며 권리 승인·원본 HTML/PDF 재취득·독립 서명 근거가 아니다. 입력/검사 기준을 같은 PR에서 함께 고치는 경우나 원자적 snapshot 보장을 새로 제공하지 않는다. 기존 입력 안정성의 전후/관측 한계는 그대로다.

원고200파일·색인 JSON/Markdown·schema/catalog/lock·두 검토 대장·목표 차이9건과 원천 실행 표기2건의 HOLD를 보존한다. 사람 판단0, rights UNKNOWN·전문가/권리·정식 매핑·공개 HOLD, publishable=false다. 앱/API/운영 DB 연결·예제/제품/브라우저 실행·외부 원천 취득·승인·공개·병합·runner/결제 설정 변경은 수행하지 않는다.
