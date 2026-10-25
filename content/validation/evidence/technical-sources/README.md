# 기술 출처 원형 결속 검사 근거

기준 Draft #93 HEAD: `e899da9f3d4ca7cc9434772ef1164923334a42fd`.

| 파일 | 실제 기록 |
| --- | --- |
| before-probes.json | 이전 구현에서 원형 ID 변조·다른 유효 참조 교체·참조 삭제·로컬 id 중복·snapshotFile 삭제가 다섯 필수 검사 PASS. 권리 UNKNOWN 누락은 이미 STRUCTURE_INVALID/FAIL인 대조군 |
| after-probes.json | 다섯 새 결함은 정식 엔진71문서 PASS·입력 안정성 PASS·기존 해시 불일치0이어도 전체 FAIL. 권리 대조군은 기존 스키마 FAIL 유지 |
| aggregate-result.json | 현재 입력에 python scripts/editorial_validation.py 실행. 필수5개 PASS·기술93/로컬 snapshot86/미캡처 HOLD7·정의619·입력233/검증 기준14/관측209경로 일치 |
| full-schema-result.json | 현재 입력에 python scripts/content_schema_validation.py 실행. 기존71문서 Draft202012 엔진·교차 파일 검사 PASS와 미캡처7건의 상세 HOLD/NOT_RUN 목록 |
| targeted-regressions.txt | 새 기술 출처 회귀26개 실제 실행 로그 |
| full-regressions.txt | hash lock 설치 환경의 python -m unittest discover -s tests -p 'test_*.py' -v 전체 실제 실행 로그. 종료 후 저장 |
| source-preservation.json | 원고200파일·원본 색인·schema/catalog/lock·검토 자료·기존 회귀 소스와 workflow jobs/permissions·제품 workflow 보존 대조 |

프로브는 C12 실제 원형과 유효한 기존 참조를 사용한다. **임시 색인의 metadata blobSha도 맞춰** 단순히 오래된 해시 때문에 거부하는 경우와 구분했다. source snapshot이나 실제 저장소 원고·색인은 수정하지 않았다. 권리 UNKNOWN/HOLD 누락 검사는 기존 스키마가 이미 구현했으므로 재구현하지 않는다.

26개 회귀는 정상93행·86캡처·7HOLD의 무변경/네트워크·예제 실행 금지, 원형/참조 ID 일치, 유효 참조 교환, 누락된 참조/부모 ID/local id, 로컬 중복, 잘못된 타입·형태·배열, 직접/중복 참조 형태, 캡처된 기술 출처의 반복 인용 허용과 두 실제 통합 실패를 다룬다. snapshot 선언 삭제와 역사적 미캡처 원형 변경도 거부한다. 기존 UNKNOWN/HOLD 스키마의 거부도 확인한다.

미캡처7건은 C02 N1/N2·C03 N3의 과거 메모3건과 C04~C07 T-NIST-1~4의 Library 원본 pointer만 있는 역사 인용4건이다. 정확한 moduleId/local id와 의미 JSON 지문을 검사 코드에 고정하며, 일치해도 snapshotValidation=NOT_RUN·HOLD다. 93건 전체 캡처가 검증됐다는 뜻이 아니며 새 미캡처 기록이나 snapshot 삭제를 추가 HOLD로 조용히 받아들이지 않는다. 독립 서명이나 원본 HTML/PDF 재취득은 아니다.

기술 인용은 소유 정의가 아니므로 기존 모듈 정의619개를 늘리지 않는다. 모듈17/843자산·공유1실습/11자산·학습 안내202원형·정식71문서와 기존 목표 warning9건을 유지한다. 새 런타임 DTO·승인 엔진·스키마/의존성 변경은 없다.

이 기록은 로컬 결과다. 원격은 제출 뒤 새 HEAD의 run/job/runner/steps를 별도 관찰한다. 단계가 없으면 NOT_RUN이고 로컬 PASS를 원격/제품 PASS로 표시하지 않는다. 사람 판단0·UNKNOWN/HOLD·publishable=false, 기존 비원자적 입력 안정성의 한계와 원천 실행 표기 등 HOLD를 유지한다. 앱/API/운영 DB·외부 원천 신규 취득·승인·공개/배포·병합·runner/결제 설정 변경은 없다.
