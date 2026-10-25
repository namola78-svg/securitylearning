# C03 공유 안내 통합 — 실제 로컬 검증

2026-10-25 KST. #86 HEAD `2f22472ee4677a9acb1c8cecc812c8f11b7e7b4f`에 #85 HEAD `93394902bb41c52345a67083fad5ef9c97983cbb`의 변경14개 blob을 그대로 적용했다. 기존 안내/공통/정식 엔진 검증기를 재사용했다.

| 검사 | 실제 결과 | 원시 기록 |
| --- | --- | --- |
| 새 공유 안내 정상·변조·누락 | **28/28 PASS** | shared-guide-regressions.txt |
| 전체 Python, skip0 | **270/270 PASS** | full-regressions.txt |
| 정식 Draft202012 엔진 | **71문서 PASS**, 기존67+안내4 | full-schema-result.json |
| 모듈 교차 파일 | **17모듈/843자산 PASS**, 오류0 | editorial-result.json |
| 공유 별도 정합성 | **1사례/11자산/1실습 PASS** | editorial-result.json |
| 안내 | **2안내/202선택 레코드**(C02 92/C03 110) | editorial-result.json |
| 대상 밖 연결 | **8회 HOLD**, 원래 ID/순서 보존 | editorial-result.json |
| 활동의 과거 실행 맥락 | **3개 모두 이번 실행 NOT_RUN/HOLD** | editorial-result.json |
| 검토 대장 재생성 확인 | **9건 HOLD, 사람 판정0, PASS** | pending-review-result.json |
| 원고·편집 ID 보존 | **200파일 및 #85 변경14개 blob 일치** | source-preservation.json |

기존240개+새28개 stdlib 회귀+정식 엔진 프로필/설명 입력 회귀2개=270개다. 기존 문서 수 assertion은69→71로 갱신했다. C03 새 메타데이터 형태를 기존 간단 형태로 바꿔 공유 실행 맥락 검사를 우회하거나 숫자0을 boolean false로 쓰는 것도 거부한다.

`before-integration-shape-errors.json`은 #85 원고를 기존 #86에 그대로 적용했을 때 두 형태 차이로171개 구조 오류가 난 결과다. `initial-table-cell-type-failures.txt`는 새 표 schema의 문자열 전용 셀 가정 때문에26개 중22개가 선행 구조 오류로 실패한 기록이다. 900/901/1200/1201초는 원고에 있던 숫자이므로 원고를 고치지 않고 셀 계약을 숫자/문자열로 바로잡았다. `intermediate-regressions.txt`의268개 PASS는 마지막 두 경계 회귀 추가 전 결과이며 최종 판단은270개 로그다.

전체 회귀/정식 엔진은 기존6의존성 hash lock으로 설치한 CPython3.12/Linux x86_64 환경에서 실행했다. 안내 회귀·공통 검사·인계 검사는 stdlib Python에서도 실행했다. workflow는 PyYAML6.0.3으로 두 job과 경로 trigger를 확인했다. 새28개 회귀는 기존 `test_*integrity.py`에도 포함된다.

원천 판은 모듈15/C02 안내17/C03 안내19로 분리했다. 전체 HTML/공식 PDF 바이트 해시·미정의 투영 알고리즘 전체·교육 정확성/효과·권리 허가를 검증했다고 주장하지 않는다. captured 값·명시된 문자열 해시와 각 역할의 실제 연결을 검사한다. 개념 힌트 기존1건의 HOLD도 자동 해제하지 않는다.

원격 결과는 제출 후 PR 본문에서 run/job/runner/steps로 별도 기록한다. 로컬 PASS는 원격/제품 PASS가 아니다. 실제 새 학습 예제·제품/브라우저·앱/API/운영 DB·외부 원본 취득·전문가/권리 승인·공개는 NOT_RUN/HOLD다. UNKNOWN/HOLD·publishable=false와 사람 판정0을 유지했다.
