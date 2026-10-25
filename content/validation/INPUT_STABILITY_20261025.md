# 검사 전후 입력과 실제 읽기 해시의 일치

고정 기반은 #89 HEAD `0be32289c051266ac4ee6850bb5f7e9d37687453`다. 기존 네 편집 검사와 JSON 스키마·검토 대장 규칙을 재사용한다. 원고·편집 ID·권리/승인 상태를 바꾸지 않는다.

## 재현한 공백과 처리

임시 복사본에서 마지막 securityReview 검사가 파일을 읽은 직후 C02 본문을 바꿨다. 기존 네 내용 검사는 모두 PASS이고 전체도 PASS였지만 종료 시점의 원고는 읽은 값과 달랐다. `evidence/input-stability/before-gap-probe.json`은 그 사실을 보존한 기록이다.

같은 `python scripts/editorial_validation.py` 명령에 required=true인 inputStability를 추가한다. 기존 네 내용 검사와 이 검사까지 모두 PASS여야 전체 PASS다. 기존 포인터/출처/권리/온톨로지 검증을 다시 구현하지 않고 읽기 영수증을 결속한다.

| 대조 | 실제 범위 |
| --- | --- |
| 콘텐츠 목록 | content 바로 아래 파일, content/drafts 전체, content/validation/review 전체. 현재233파일 |
| 검증 기준 목록 | 실행 중인 검증기 저장소의 Python9개 및 schema3개·ontology catalog·hash lock. 총14파일 |
| 개별 검사의 읽기 | 기존 inputSha256 및 정식 엔진 문서 해시. 대장 두 검사도 실제 읽은 원형/입력·대장 JSON/Markdown 해시를 반환. 현재209개 경로 |
| 전후 일치 | 파일 바이트·파일 집합·파일/symlink 종류·해결된 내부 대상의 전후 비교 |
| 관측 해시 일치 | 어느 단계가 실제 읽었다고 기록한 해시도 시작 시 목록과 같아야 함. 목록 밖 실제 참조는 INPUT_COVERAGE_GAP으로 거부 |

검사 대상 콘텐츠와 검증기/기준 목록을 별도 namespace로 구분하며 `--root` 임시 콘텐츠가 검증 코드의 catalog/schema를 대체하지 못한다. 정식 엔진6의존성의 실제 판도 통합 결과에 기록한다. lock 설치의 바이트 검증과 제3자 패키지 전체 실행 파일의 독립 서명을 제공하는 것은 아니다.

두 대장의 inputSha256 추가는 읽기 영수증이다. 원형·JSON 대장·렌더링 규칙·전문가 판단 필드는 변경하지 않는다. 입력 목록의 각 값과 정렬 JSON SHA-256 지문, 달라진 경로/관측 불일치 목록을 결과에 기록하며 본문을 진단에 복제하지 않는다.

## 실패와 범위

- CONTENT_INPUT_CHANGED: 원고·snapshot·대장·루트 파일의 바이트/목록/대상 변경.
- VALIDATOR_INPUT_CHANGED: 검사 코드·schema/catalog/lock 변경.
- GATE_INPUT_HASH_MISMATCH: 실제 읽기 해시가 시작 시 바이트와 불일치.
- INPUT_COVERAGE_GAP: 어떤 검사가 실제 읽은 파일이 초기 목록에 없음. 새 출처 위치를 추가하면 검사 목록도 별도 검토해야 하며 조용히 제외하지 않는다.
- INPUT_INVENTORY_INVALID: 초기/종료 목록을 안전하게 확보하지 못함. 누락·깨진 symlink·content 밖 대상·디렉터리 symlink 등을 허용하지 않는다.

content/evidence 및 content/validation/evidence의 결과물은 기본 입력 범위에서 제외해 보고서가 자기 자신의 입력이 되는 것을 피한다. 하지만 검사에서 그 경로를 실제 입력으로 참조하면 읽기 영수증과 목록의 대조가 실패한다. Python __pycache__도 입력에서 제외하며 실제 참조할 경우 같은 범위 누락을 거부한다. 결과는 stdout 또는 content 밖 파일에 저장한다.

초기 목록이 유효하지 않으면 콘텐츠 검사에 안전한 입력 범위를 보장할 수 없으므로 네 내용 검사는 NOT_RUN이며 전체 FAIL/exit1이다. 초기 목록이 정상인 경우에는 내용 검사 실패가 있어도 나머지를 시도하고 종료 목록도 확인한다. 엔진 부재는 fullSchema NOT_RUN/전체 FAIL/exit2, 다른 결함은 exit1, 전체 PASS는 exit0다. 원격 CI 미실행 판정은 별도로 한다.

## 한계와 보존

전후/관측 해시 비교는 파일 잠금·원자적 snapshot·독립 서명이 아니다. 바뀌었다가 모든 관측 전에 원래 값으로 돌아오는 ABA 변경이나 같은 PR에서 기준 코드와 자료를 함께 고치는 경우까지 막는다고 주장하지 않는다. 변경 가능한 작업 디렉터리를 적대적 파일시스템에서 격리하는 sandbox도 아니다. 엄격한 재현이 필요하면 고정 Git checkout 등 외부 불변 경계에서 실행하고 그 경계 자체를 검토해야 한다.

이번 변경은 원고200파일·ID·정답·배점·공식 판/정의/매핑·schema/lock·두 검토 대장을 보존한다. 모듈17/843자산·공유11자산·안내202원형·C14/C15 107원형·정식71문서의 검사 범위는 그대로다. 목표 차이9건·원천 실행 표기2건과 다른 맥락 HOLD를 해제하지 않는다.

사람 판정0, rights UNKNOWN·전문가/권리/정식 온톨로지·매핑/공개 HOLD·publishable=false다. 앱/API/운영 DB·학습 evidence/canonical 쓰기·예제/제품/브라우저 실행·외부 원본 취득·승인·공개/배포·결제/runner/필수 검사 설정 변경은 없다. 원격 실제 단계가 없으면 NOT_RUN이며 로컬 PASS를 원격 PASS로 표시하지 않는다.
