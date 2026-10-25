# 기존 교재 v47 → 7개 과정 콘텐츠 연결

기존 교재에서 집필한 과정별 원고14개를 GitHub에 실제 본문·문제·답안·해설과 함께 가져왔다. 각 과정에 원고2개, 학습목표5개, 문항5개를 연결한다. 원본 ID와 원문을 유지한 재사용이며 신규 집필 수로 더하지 않는다.

| 과정 | 내부 유형 | 재사용 원고 | 학습목표 | 문항 | 이 기준 트리의 별도 과정 패키지 |
| --- | --- | --- | --- | --- | --- |
| [ISMS-P 인증심사원](courses/isms-p.ko.md) | credential | TA01·TD01 | 5 | 5 | 1 |
| [CPPG 개인정보관리사](courses/cppg.ko.md) | credential | TA02·TD02 | 5 | 5 | 1 |
| [정보보안기사](courses/security-engineer.ko.md) | credential | TA03·TD03 | 5 | 5 | 1 |
| [정보보안산업기사](courses/security-industrial.ko.md) | credential | TA04·TD04 | 5 | 5 | 1 |
| [SW보안약점진단원](courses/sw-weakness.ko.md) | program | TA07·TD07 | 5 | 5 | 0 |
| [정보처리기사](courses/information-engineer.ko.md) | credential | TA05·TD05 | 5 | 5 | 0 (기존 후보 모듈17개 별도) |
| [정보처리산업기사](courses/information-industrial.ko.md) | credential | TA06·TD06 | 5 | 5 | 0 |

## 연결 의미와 범위

[bridge.json](bridge.json)의14개 연결은 `EDITORIAL_AUDIENCE_ONLY / PROPOSED`다. 원고의 학습목표·문항·20개 기존 편집 개념 ID를 따라 탐색할 수 있다. 같은 개념 ID를 여러 과정에서 참조하되, 과정·유형·학습목표를 합치거나 공식 동등성을 선언하지 않는다. 기존 과정 패키지4개의 개념과 이 교재 개념의 동일성도 자동 판정하지 않는다.

원본14개 읽기 자료·35개 목표·35개 문항의 `NOT_REVIEWED`를 그대로 보존했다. 원본에 중첩된 과거 맥락의 `PROPOSED`도 바꾸지 않았다. 새 연결의 `PROPOSED`는 승인 승격이 아니다. 공식 판본·출제영역 연결은 미확정이며 `mappedTo`·`sameAs`·선수 관계·canonical 기록을 만들지 않았다. 공개 HOLD·권리 UNKNOWN·과정 전체 완성0을 유지한다.

현재 기준은 Draft PR #113, `6f63abd7a9d3eb783f3e75e023a3b7549752b785`다. 교재는 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html` v47, 콘텐츠 개정 `1.47-seven-track-domain-content-draft`다. 교재 HTML 원본의 SHA-256과 선택한 JSON 값의 해시를 별도로 기록했다. [source-values.json](source-values.json)은 선택한224개 원본 값을 보존하며 전체 교재나 모든 출처의 완전한 전이 그래프를 포함하지 않는다. HTML 전체의 재검증은 명시된 원본이 있어야 가능하다.

## 기존 166문항과의 연결

정보처리기사17개 후보 모듈의166문항은 모두 교재 원본 ID로 연결된다. 질문·답안·해설이 공백 정규화 후 모두 일치하는 문항154개, 하나 이상 다른 문항12개다. [문구 차이12개](QUESTION_VARIANTS.ko.md)와 [전체 대장](question-reconciliation.json)에 양쪽 내용을 남겼다. 일치는 정답·의미·권리 승인과 다르고, 차이는 오류 판정과 다르다. 검토자와 판정은 비어 있다. 기존 GitHub 문제와 정답은 덮어쓰지 않았다.

이번35문항은 이166문항과 원본 ID가 겹치지 않는 기존 교재 보충 문항이다. 전체351문항을 모두 가져온 상태가 아니며, 전체 교재·기존17모듈·별도 과정 패키지·이 보충 원고의 수를 합쳐 완성률로 쓰지 않는다.

## 실행과 검증

`python3 scripts/handbook_programme_bridge.py`는 원본 값 해시,7개 과정 유형,14개 연결,학습목표·문항 상호 참조,공통 개념 색인,기존 원고 해시,166문항 차이 대장,생성된 한국어 원고를 읽기 전용으로 대조한다. `python3 -m unittest discover -s tests -p test_handbook_programme_bridge_integrity.py -v`는 문구 유실·잘못된 과정 연결·권리/공개 승격·학습자 결과 창작 등의 변형을 거부하는 회귀 검사다.

과거 TD04 Bash 파이프라인8회의 [실행 기록](domain-shell-execution-validation.json),당시 입력,검증 코드,7개 과정 출처 스냅샷을 보존했다. 이 연결 작업에서는 교육용 셸·SQL·네트워크·제품 테스트를 새로 실행하지 않았다. 학습자 워크시트는 NOT_OBSERVED이며 점수를 기록하지 않았다. 로컬 연결 검사와 원격 CI·전문가 검토·운영 공개는 별도다.
