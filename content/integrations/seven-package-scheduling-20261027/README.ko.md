# 7패키지 보존 + 운영체제 보충 읽기 통합 후보

2026-10-27 Asia/Seoul · PR #131 + #134 고정 입력 · 운영 공개 HOLD

[통합 색인](index.json) · [입력 고정·계보](inputs.json) · [검증 결과](validation.json) · [시간표·개념 경계 검토](review.ko.md)

독립 패키지 **7개 / 편집 엔티티 250개 / 내부 관계 816개 / 학습목표 경로 26개**를 보존한다. 7개 과정은 자격 과정 6개와 교육 프로그램 1개이며 완성 과정은 0개다. 스케줄링은 여덟 번째 독립 패키지가 아니다.

| 보충 자료 | 편집 엔티티 | 내부 관계 | 별도 목표 경로 |
| --- | ---: | ---: | ---: |
| SELECT | 37 | 111 | 4 |
| 프로그램·프로세스 | 38 | 120 | 4 |
| CPU 스케줄링 | 38 | 125 | 4 |

SQL의 [테이블·키](../../drafts/info-process-industrial-engineer/tables-keys/lesson.ko.md) → [SELECT](../../drafts/info-process-industrial-engineer/tables-keys/select-reading/lesson.ko.md) → [JOIN](../../reused/handbook-v47/sql-join/reader.ko.md)을 유지한다.

운영체제는 [프로그램·프로세스 기초](../../drafts/info-process-industrial-engineer/process-basics/lesson.ko.md) → [CPU 스케줄링 기초](../../drafts/info-process-industrial-engineer/scheduling-basics/lesson.ko.md) 순서로 읽는다. 편집상의 읽기 순서이며 canonical 선수 관계·공식 출제기준 매핑이 아니다. SQL 경로와 별도다.

FCFS/RR의 3개 입력 묶음·6개 시간표, 문항·해설·학습목표·원래 ID를 그대로 연결한다. 결합 범위 고유 ID는 기존 346 + 스케줄링 38 = 384개다. 기존 S-EVIDENCE-SCOPE 재사용 1건만 중복 제외하며 새 ID 충돌은 허용하지 않는다. SQL 경계 10건·프로세스 문맥 4건·스케줄링 문맥 4건은 서로 다른 PROPOSED 참조 집합이다.

FIFO 자료구조, 가상 CPU 정책, 실제 PID 관찰, 실제 API·DB·화면 응답 측정을 구분한다. 시간표 검산은 실제 커널 스케줄링·실시간 성능·학습자 성취 검증이 아니다. 새 관계를 sameAs·공식 매핑으로 바꾸지 않는다. TA07 워크북과 TD07 경계, 기존 원고·문항·답·검사기·스키마·hash lock·과거 receipt는 보존한다.

재현은 저장소 루트에서 다음과 같이 실행한다. 기존 hash lock의 CPython 3.12 엔진이 필요하다.

```bash
python scripts/seven_package_companion_integration.py
python scripts/scheduling_basics_review.py
python scripts/seven_package_scheduling_integration.py
python -m unittest discover -s tests -p test_seven_package_scheduling_integration.py -v
```

실제 실행 결과는 이 폴더의 새 기록에서만 확인한다. 이전 PR의 PASS를 이번 검사로 재사용하지 않는다. RDF/SHACL·전체 제품·실제 커널 검사는 NOT_RUN으로 남는다. canonical 승인·전문가 승인·공식 매핑·권리 승인·운영 공개 HOLD, rightsStatus=UNKNOWN, publishable=false를 유지한다.
