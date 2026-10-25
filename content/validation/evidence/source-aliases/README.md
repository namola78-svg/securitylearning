# 출처 ID 별칭 공통 검사 근거

기준 Draft #92 HEAD: `316af72508ad599753a71623313c481d7acb1c4d`.

| 파일 | 실제 기록 |
| --- | --- |
| before-probes.json | 이전 구현의 임시 C12 문항·카드·기술 출처 참조에서 entityId와 다른 sourceEntityId를 추가해도 다섯 필수 검사 모두 PASS |
| after-probes.json | 같은 세 입력이 SOURCE_ID_ALIAS_MISMATCH/전체 FAIL. 정식 엔진71문서와 입력 안정성 PASS도 별도 단언 |
| aggregate-result.json | 현재 입력에 python scripts/editorial_validation.py 실제 실행. 필수5개 PASS·정의619·콘텐츠233/검증 기준14/관측209경로 일치 |
| full-schema-result.json | 현재 입력에 python scripts/content_schema_validation.py 실제 실행. 기존71문서 Draft202012 엔진과 교차 파일 검사 PASS |
| targeted-regressions.txt | 새 별칭 회귀28개 실제 실행 로그 |
| full-regressions.txt | hash lock 설치 환경에서 python -m unittest discover -s tests -p 'test_*.py' -v 실제 실행하고 종료 뒤 저장한 전체 로그 |
| source-preservation.json | 원고200파일·원본 색인 JSON/Markdown·schema/catalog/lock·검토 자료·기존 회귀 소스와 workflow jobs/permissions·제품 workflow 보존 대조 |

전후 프로브는 실제 기존 entityId/포인터/entitySha256을 그대로 둔 채 모순된 뒤 별칭만 추가한다. **임시 색인의 해당 파일 blobSha도 맞춰** 해시가 오래돼서 거부하는 경우와 구분했다. snapshot 자체나 실제 원고·색인은 수정하지 않았다.

28개 회귀는 일곱 역할별 같은 이중 별칭/다른 이중 별칭/기존 대체 조회(21개), 정상 전체 입력의 읽기 전용·네트워크/예제 실행 금지, 네 참조 위치, ID 모두 누락, null/빈 값/타입 변조와 실제 세 통합 실패를 다룬다. 직접 참조의 부모 ID 대조와 본문 결속처럼 기존에 이미 거부하던 경우를 새 공백이라고 주장하지 않는다. 저수준 대체 조회 보존을 새 런타임 DTO 승인으로 표시하지 않는다.

정식 엔진71문서·모듈 정의619·17모듈/843자산·공유1실습/11자산·학습 안내202원형은 그대로다. 단일 필드도 기존 캡처 조회·역할·포인터·해시·버전 검사를 거쳐야 하며, 두 값이 같다는 사실만으로 승인되거나 누락 검사를 생략하지 않는다.

이 기록은 로컬 결과다. 원격은 제출 뒤 새 HEAD의 run/job/runner/steps로 따로 관찰하고 단계가 없으면 NOT_RUN이다. 로컬 PASS를 원격/제품 PASS로 표시하지 않는다. 원본 신규 취득·원본 진위·권리/전문가 승인·교육 의미 동등성·원자적 snapshot 증명이 아니다.

사람 판단0·목표 차이9건과 원천 실행 표기2건 등 HOLD, UNKNOWN/HOLD·publishable=false를 보존한다. 앱/API/운영 DB·canonical/학습 evidence 쓰기·예제/제품/브라우저 실행·승인·공개/배포·병합·runner/결제 설정 변경은 없다.
