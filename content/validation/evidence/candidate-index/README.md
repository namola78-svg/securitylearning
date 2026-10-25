# 후보 모듈 색인 공통 검사 근거

기준 Draft #90 HEAD: `ac3b50f9cc0c124766d15026ba0c08bd2e52e203`.

- `before-probes.json`: 이전 구현의 임시 복사본에서 행 중복·색인 삭제·권리 APPROVED·모듈 총계999가 다섯 필수 검사에서 모두 PASS.
- `after-probes.json`: 같은 네 임시 변조가 전체 FAIL. inputStability는 PASS여도 편집 규칙이 거부한다. 색인 삭제는 editorial/fullSchema의 INDEX_REQUIRED이며 부분 입력을 허용하는 두 검토 대장의 PASS가 이를 덮지 못한다.
- `aggregate-result.json`: 현재 저장소에 `python scripts/editorial_validation.py`를 실제 실행한 stdout. 다섯 required 검사 PASS, 콘텐츠233/검증 기준14/관측209경로 지문 일치. 전문가·권리·공개 승인 의미 없음.
- `full-schema-result.json`: 현재 저장소에 `python scripts/content_schema_validation.py`를 실제 실행한 stdout. Draft202012 엔진71문서와 교차 파일 검사 PASS. 색인은 새 스키마 문서로 계산하지 않는다.
- `full-regressions.txt`: hash lock으로 설치한 Python 환경에서 `python -m unittest discover -s tests -p 'test_*.py' -v`를 실제 실행하고 종료 후 저장한 전체 로그. 새 색인 회귀45개를 포함한다.
- `source-preservation.json`: 원고200파일·색인 JSON/Markdown·기존 schema/catalog/lock·검토 자료가 기준과 바이트 동일하고 workflow의 jobs/permissions와 제품 workflow가 보존됨을 대조한 영수증.

새 회귀는 정상·읽기 전용 입력, 중복 행/ID/경로 별칭/매핑 ID, 삭제/누락, 편집 ID·정의 개정·프로그램·원천 핀/위치, 네 파일의 대상·Git blob 해시, 권리/공개 필드 누락·승인/쓰기 주장·bool/정수 혼동과 총계 변조, 두 CLI의 누락 실패와 통합 실패를 포함한다. 부분 모듈 Python API의 기존 동작도 명시적으로 확인한다.

기존 포인터·목표 대장 freshness·과거 실습 receipt 교환·입력 범위 회귀는 새 색인 바이트 규칙 때문에 원래 검사에 도달하기 전에 실패할 수 있다. 그 네 회귀의 **임시 입력**에서만 해당 색인 blobSha를 맞춰 각각의 원래 검증을 계속 단언한다. 실제 색인/원고/대장은 재생성하거나 수정하지 않는다.

실행 환경의 jsonschema4.25.1 등 여섯 의존성 판은 두 JSON 결과에 있다. 라이브러리/공식 PDF 신규 취득, 예제·제품·브라우저/실제 인증/HTTP/운영 DB 실행은 NOT_RUN이다. 사람 판단0·UNKNOWN/HOLD·publishable=false를 보존한다.

이 기록은 로컬 결과다. 원격 CI는 PR 제출 뒤 해당 HEAD의 run/job/runner/steps를 따로 확인한다. 실행 단계가 없으면 NOT_RUN이며 로컬 PASS를 원격 PASS로 표시하지 않는다. 원본 원천 취득·독립 서명·권리/전문가 승인·원자적 snapshot을 제공하지 않는다.
