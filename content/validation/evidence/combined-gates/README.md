# 필수 네 편집 검사 통합 — 실제 로컬 결과

2026-10-25 KST. 고정 #88 `f5241323ee88cb2a4227d84b110c05e64e16e24f`와 #87 `cd23800ab7aad129ede3ce554c93e2938abdea6d`의 검토 자료를 한 입력에서 검사했다. 기존 엔진·검사 알고리즘을 재사용했다.

| 검사 | 실제 결과 | 원시 기록 |
| --- | --- | --- |
| 통합 필수4검사 | **모두 PASS** | aggregate-result.json |
| 새 통합 실행기 회귀 | **8/8 PASS** | aggregate-regressions.txt |
| 기존 C14/C15 대장 회귀 | **30/30 PASS** | security-regressions.txt |
| 전체 Python, skip0 | **308/308 PASS** | full-regressions.txt |
| 모듈/공유/안내 공통 정합성 | **17모듈/843자산·공유11자산·안내2개/202원형 PASS** | editorial-result.json |
| 정식 Draft202012 엔진 | **71문서 PASS** | full-schema-result.json |
| C02/C03 목표 대장 | **9건 HOLD·사람 판정0·PASS** | objective-review-result.json |
| C14/C15 분류/과거 근거 대장 | **107선택/동일89엔티티·4실습 연결·PASS**, 사람 판정0 | security-review-result.json |
| 원고/스키마/lock 보존 | **원고200파일·로컬 부모348파일 동일** | source-preservation.json |
| 문서 로컬 링크 | **5개 진입/검토 문서의283개 파일/fragment PASS** | document-links.json |

270+30+8=308이며 #87의211과 #88의270을 단순 합산하지 않았다. 정식71은 module17/practice17/snapshot29/공유4/안내4이고 검토 대장/선택107원형을 정식 runtime DTO 문서로 추가하지 않았다. 과거 고유38함수 호출과 공유18요청/6제약 거절을 이번 회귀 수나 새 실행으로 합산하지 않는다.

8개 통합 회귀는 실제 네 검사 정상/읽기 전용·네트워크/실행 금지, 두 JSON 대장 승인 변조, Markdown 단독 변조, 자산 UNKNOWN 누락, 선택 원천 삭제, 예상 밖 엔진 오류 후 나머지 검사 지속, `python -S` 엔진 부재 NOT_RUN/exit2를 포함한다. 스키마만 PASS해도 필수 대장 변조가 전체 FAIL을 만든다.

전체/정식 엔진은 기존6의존성 hash lock 설치 CPython3.12/Linux x86_64 환경이다. stdlib 검사/대장 확인과 정식 엔진을 구분한다. 새 실행기는 설치/네트워크/파일 수정 기능 없이 기존 함수를 호출하고 결과를 stdout으로 내보낸다. workflow YAML 두 job과 통합/대장 필수 step을 파싱해 확인했다.

이 폴더 밖에서 가져온 #79/#83/#84/#87의67/171/191/201/211 기록은 각 고정 입력의 이력으로 보존했다. 통합 결과로 덮어쓰지 않았다. source.json과 security JSON 대장·원고·영수증을 그대로 재사용하고 security Markdown의 고정67 설명만 일반화했다.

원격 실행은 제출 후 PR 본문에서 별도로 관찰한다. 로컬 PASS는 원격/제품 PASS가 아니다. 목표 차이9건·원천 실행 표기2건·안내 맥락/외부 연결의 HOLD와 사람 판정0·rights UNKNOWN·publishable=false를 유지했다. 전문가/권리 승인·공개·앱/API/운영 DB 연결·예제/브라우저/제품 실행·새 외부 원본 취득은 수행하지 않았다.
