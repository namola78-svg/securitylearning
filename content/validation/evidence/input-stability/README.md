# 입력 안정성 — 실제 로컬 검증

2026-10-25 KST. 고정 부모 #89 `0be32289c051266ac4ee6850bb5f7e9d37687453`의 원고와 네 내용 검사를 재사용했다.

| 검사 | 실제 결과 | 원시 기록 |
| --- | --- | --- |
| 변경 전 프로브 | 네 내용 검사 PASS/전체 PASS였지만 마지막 읽기 후 원고 변경됨 | before-gap-probe.json |
| 변경 후 프로브2종 | 네 내용 검사 PASS여도 마지막 변경/실제 읽기 범위 누락 때문에 전체 FAIL | after-gap-probes.json |
| 신규 안정성 회귀 | **21/21 PASS** | targeted-regressions.txt |
| 전체 Python, skip0 | **329/329 PASS** | full-regressions.txt |
| 네 내용 검사+입력 안정성 | **5개 필수 결과 모두 PASS** | aggregate-result.json |
| 입력/검증기 전후 지문 | **233콘텐츠 파일·14검증 기준 파일 일치** | aggregate-result.json |
| 실제 읽기 대조 | **209경로** 누락/관측 해시 불일치0 | aggregate-result.json |
| 정식 Draft202012 엔진 | **71문서 PASS** | full-schema-result.json |
| 두 대장 | 목표9건 HOLD·보안107원형/네 실습 연결 PASS·사람 판정0 | objective-review-result.json / security-review-result.json |
| 원고/ID·schema/catalog/lock·대장 보존 | **원고200파일 및 대장/선택 원천5파일 동일** | source-preservation.json |

308+21=329다. 새로운 콘텐츠/권리/전문가 판단 알고리즘을 재구현하지 않았다. 기존 두 대장은 반환 결과에 읽기 inputSha256만 추가했고, 대장 JSON/Markdown/원형 자체는 바꾸지 않았다. 기존 schema와 의존성 lock도 그대로다.

21개 회귀는 정상/결정성/읽기 전용, 원고·대장 바이트 변경, 파일/모듈 추가·삭제, 동일 바이트 symlink 대상 변경·깨진 링크·경로 이탈·디렉터리 링크, 실제 읽기 해시/범위 누락, 자기 참조 결과물 제외, 검사 코드/schema/lock 변경, 절대 위치 독립성, 마지막 검사 후 변조, 범위 밖 실제 입력, 초기 목록 실패 때 내용 검사 미실행, 엔진 부재 및 CLI 실패 종료를 확인한다. `after-gap-probes.json`의 두 경우는 기존 네 내용 검사가 모두 PASS임을 별도로 단언했다.

정식 엔진과 전체 회귀는 기존6의존성 hash lock 설치 CPython3.12/Linux x86_64 환경이다. 입력 기록은 raw byte SHA-256과 목록의 정렬 JSON 지문이며 snapshot 내부의 의미 해시 검사와 별개다. source lock의 설치 검증·의존성 판 기록을 제3자 패키지 전체 바이트의 독립 서명으로 표시하지 않는다. workflow YAML과 새 경로 trigger도 확인한다.

전후/관측 해시 대조는 원자적 snapshot·파일 잠금·독립 서명·적대적 파일시스템 격리가 아니다. 관측되지 않은 ABA 변경까지 탐지한다고 주장하지 않는다. content/evidence 및 content/validation/evidence는 결과물 영역으로 제외하되 실제 입력으로 읽히면 범위 누락을 거부한다.

원격 실제 결과는 제출 후 PR 본문에서 따로 관찰한다. 로컬 PASS는 원격/제품 PASS가 아니다. 원고/편집 ID, UNKNOWN/HOLD·publishable=false·사람 판정0을 보존하며 전문가/권리 승인·공개·앱/API/운영 DB 연결·새 학습 예제/제품/브라우저 실행·외부 원본 취득은 수행하지 않았다.
