# 프로그램·프로세스 보충 단원 검토

[학습 본문·문제·카드·실습](lesson.ko.md) · [정답·해설](answers.ko.md) · [문항 구조](practice.ko.json) · [편집 그래프](learning-supplement.json)

정보처리산업기사 독자를 위한 운영체제 기초 편집 제안이다. 목표4개·본문4절·문제6개/답안 기준18개·해설6개·카드4개·실습1개를 구성했다. 38개 편집 엔티티와120개 내부 PROPOSED 관계로 연결하고 엔티티별 권리 기록38개를 둔다. 현재5과정 패키지/196엔티티/607관계와 SELECT 보충37엔티티/111관계는 그대로다. 이38개는 별도 보충 집계이며 여섯 번째 과정 패키지나 전체 완성 과정 수를 늘리지 않는다.

[학습 경로 안내](../../../INFO_PROCESS_INDUSTRIAL_STUDY_PATH_20261026.md)에서 기존 SQL 경로와 독립 OS 기초 경로를 나누어 읽는다. 정식 선수 관계는 미승인이다.

## 기존 원고와 새 범위

고정 PR #125 HEAD `c8fcd3ff4f49a6caca9be20e24c2b153cd5b2ddf`의17후보 모듈을 확인했다. C12는 셸 파일·해석기와 호출 방식, C06은 FIFO 자료구조 활동이다. 고정 통합 교재47판에서 프로세스·스레드·문맥 교환·운영체제 언급32곳을 읽었으나, 검사한 단원에서 독립 프로그램/프로세스·상태 단원을 식별하지 못했다. 이는 더 최신 교재나 저장소 외부 원고가 없다는 뜻이 아니다.

[source-review.json](source-review.json)에21개 저장소 입력 파일의 Git blob SHA/SHA-256,17개 모듈 목록, 목표/개념4개의 원형·포인터·선택값 해시를 기록했다. 고정 교재 전체 원본은 이 단원 CI 입력에 포함하지 않는다. CI는 저장소 입력과 보존한 선택값을 대조하며 전체 교재를 다시 추출했다고 주장하지 않는다.

[개념 연결 후보4건](concept-connections.json)은 셸 목표·장비 키·FIFO 목표·검증 범위 원형을 구분해 참조한다. 목표와 개념은 다른 종류이며 PID를 영구 장비 키로, READY 모형을 실제 FIFO 스케줄러로 병합하지 않는다. 후보4건을 내부120관계나 이전 개념 검토 수에 합치지 않는다.

## 실제 관찰과 자체 모형

- **P1/P2 실제 자식 관찰:** 같은 child_program.py를 Python 실행기로 두 번 지정한다. 입력 전 두 자식의 미종료 확인, 각각의 PID·부모 PID·label·의도한 종료0/7을 대조한다. PID는 동적 값이다. 부모를 포함한 실습 프로세스 수와 시스템 전체를 구분한다.
- **T1–T3 자체 상태 모형:** 명시한 사건 전이와 예상 목록을 대조한다. T1 입출력 대기/재개, T2 선점/재선택, T3 대기에서 직접 dispatch 거부다. 실제 OS의 커널 상태 추적이나 스케줄러 정책 측정이 아니다.
- **정리:** 입력·출력 통신에 자식별 timeout을 적용하고 정상/오류 경로에서 자신이 만든 자식을 회수한다. 생성 API 자체의 시간 보장과 구분한다. 시스템 전체 프로세스 탐색·다른 프로세스 종료·운영 DB·네트워크 호출은 하지 않는다.

[child_program.py](child_program.py) · [state_model.py](state_model.py) · [입력·예상](lab-cases.json) · [실행기](verify_lab.py) · [현재 실행 영수증](execution.receipt.json)

이전 수행 기록과 같은 PID 숫자가 나오지 않아도 관계·계약을 확인한다. 두 자식이 살아 있었다는 관찰은 동시 CPU 실행 관찰이 아니다. 종료0/7은 실습에서 정한 값이며 실제 업무·인가·공식 승인과 별개다. 환경·현재 코드 입력 해시는 영수증에 기록한다. Windows/WSL·다른 OS에서의 실습 실행·실제 커널 상태·CPU 동시 실행·스케줄러 정책/성능·보안 격리·학습자 성취는 검증하지 않았다.

## 검사와 한계

별도 제안 [스키마](supplement.schema.json)에서 기존 entity/relation/rights/question/exercise 정의를 원형으로 재사용하고, 보충 audience binding과 자체 labCases 정의만 달리 둔다. 기존 공통 스키마·runtime DTO는 변경하지 않는다. 기존 hash lock을 쓰는 Draft202012Validator로3문서(supplement/practice/labCases)를 검사하고 외부 schema retrieval을 차단한다.

목표→본문/문제/카드/실습, 문제→해설, 개념/합성 사례/기술 참고 연결, ID·관계 종류/방향·원형 포인터·권리/공개 HOLD·본문/답안·로컬 링크·자식 정리를 검사한다. 정답 비교는 작성물 QA이며 점수·합격선·자동 학습자 채점·성취 판정·학습 evidence 쓰기가 아니다. graph의 newRuntimeExecutions=0은 제품 runtime 실행0이며 작성 환경의 자식 관찰2개와 구분한다.

- [새 단원 QA](validation.json)
- [새 회귀](../../../validation/evidence/process-basics/new-unit-tests.txt)
- [보존 회귀](../../../validation/evidence/process-basics/preserved-unit-tests.txt)
- [기존 필수 편집 검사](../../../validation/evidence/process-basics/combined-gates.json)
- [검증 요약](../../../validation/evidence/process-basics/validation-summary.json)

재현:
```bash
python content/drafts/info-process-industrial-engineer/process-basics/verify_lab.py
python scripts/process_basics_review.py
python -m unittest discover -s tests -p 'test_process_basics.py' -v
```

기술 참고는 OSTEP 저자 공개 PDF의 관찰 판1.10 및 Python3.12 문서(페이지 표기3.12.15)의 해당 절을2026-10-26에 한정 조회했다. 문서 원문·그림·책 연습문제를 복제하지 않고 자체 코드·사건열·문항을 작성했다. 문서 바이트 SHA·재배포 권리와 독자 원고의 권리 승인은 미확인이다.

정보처리산업기사 공식 기준 판·세부 항목은 미확정, officialMappings=[]다. 정보처리기사 공식 기준·배점·난도·선수 관계를 전용하지 않는다. canonicalId/canonicalRelationId=null·관계 PROPOSED·전문가/공식 매핑/권리 승인/공개 HOLD·rightsStatus=UNKNOWN·publishable=false. 기존 V1–V5·읽기 경로·17모듈·원형/검증 기록·선행 Draft는 변경하지 않는다. 원격 CI 실행 여부는 해당 head의 Draft PR 본문에 로컬 PASS와 구분해 기록한다.
