# C02·C03 12문항 의미·채점 영향 검토

고정 기준은 PR #118 HEAD `6d436e3ad66e4688994bd555a11539530c5c7296`이다. 기존 PR #114의 질문·답안·해설 대조와 9건의 OV-* 목표 연결 검토를 재사용한 **AI 편집 분석**이며, 사람의 판정·승인 기록이 아니다.

먼저 [12문항 병렬 검토표](HANDOFF.ko.md)를 읽는다. 각 문항의 원본 ID·양쪽 원문·JSON 위치·현재 루브릭·목표 연결·해당 본문·판단 근거·전문가 결정 질문을 담았다.

| 잠정 분류 | 문항 |
| --- | --- |
| 표현·근거 명료화 중심 4 | C02 Q1·Q2, C03 Q1·Q3 |
| 평가기준 경계 확인 5 | C02 Q3·Q4·Q5, C03 Q2·Q4 |
| 평가 과제·범위 변경 3 | C02 Q6, C03 Q5·Q6 |

높은 우선순위 3건에서는 포함 범위와 실제 시험/승인 구분, 보완 대상 지목과 추적 기록 구성, 수학적 검증과 제품 보안 시험의 차이를 먼저 판단한다. 단순한 부정 결론이나 원본 ID 일치로 정답 동등성을 승인하지 않는다. 응답 요소를 추가하면 필수 채점 시 허용 만점 답안 집합은 좁아질 수 있다.

해당 12문항의 GitHub 편집 배점은 각각 2점이다. v47 Question 엔티티에는 수치 루브릭이 없어 양쪽 배점 변화·동일 점수는 확정할 수 없다. 현 루브릭의 ‘또는’을 ‘그리고’로 강화하지 않는다.

## 재현

저장소 루트에서 Python 표준 라이브러리만으로 실행한다.

```bash
python3 scripts/question_variant_review.py
python3 -m unittest discover -s tests -p 'test_question_variant_review.py' -v
```

검사 기본값은 **현재 checkout의 실제 원고**다. 보관 스냅샷을 현재 입력으로 대신 검사하지 않는다. 회귀만 provenance에 고정된 29개 실제 파일을 임시 폴더로 복사해 변형하며 원고를 쓰지 않는다.

다른 원고와 새 교재를 읽기 전용으로 대조하려면:

```bash
python3 scripts/question_variant_review.py \
  --repository-root "/path/to/securitylearning" \
  --handbook-html "/path/to/handbook.html"
```

166문항의 sourceEntityId로 짝을 찾고 텍스트·질문 전체 레코드·루브릭·목표 연결·원고/답안/목표 본문의 해시 변경을 감지한다. 문항 추가·삭제·중복과 변경 전/후 문장을 구분한다. 원본 바이트의 공백 변경도 알리되 공백 정규화 일치 개수는 별도로 계산한다.

GitHub source-values가 갱신되지 않은 새 교재는 --handbook-html로 제공해야 감지할 수 있다. 원본 전체 HTML은 중복 저장하지 않았으며 당시 선택 엔티티 210개만 [원본 추출](sources/handbook-v47-extract.json)에 보존했다. 원본 v47 바이트 SHA-256과 선택 값224개 직접 대조 결과는 [출처](provenance.json)에 있다.

- 종료0: PASS_INPUTS_UNCHANGED_NOT_SEMANTIC_APPROVAL.
- 종료2: REVIEW_REQUIRED. 차이와 입력 변경을 알린다.
- 종료3: INVALID_INPUT. 잘못된 구조·중복 ID 등을 알린다.

기준선 자동 갱신·원고/질문/답안/해설/배점 덮어쓰기 기능은 없다. 166문항은 기존 정보처리기사 대조 범위이며 다른 과정 전체 검증을 뜻하지 않는다.

## 자료와 기존 기록

- [분석12건](analysis.json), [양쪽 근거](evidence.json), [빈 사람 검토표](review-sheet.json).
- [166문항 기준선](baseline.json), [29개 입력 핀](provenance.json).
- [이번 통합 결과](VALIDATION.json), [독립 패키지 당시 결과](STANDALONE_VALIDATION.json).
- [통합 구현·재사용 출처](INTEGRATION_INPUTS.json).

analysis/evidence/provenance/원본 추출/빈 검토표는 앞서 작성한 독립 패키지의 바이트를 보존한다. baseline의 166문항 기준과 세 검토 입력 핀도 그대로다. 독립 패키지의 23회귀 기록을 이번 실행 수로 재표시하지 않는다. 이번 회귀는 같은 23개를 저장소에 맞게 연결하고 미검증 검토자/판정 및 검토표 누락 차단2개를 더한 25개다.

기존 sourceReference v8/currentSourceReference v15, 교재 v47의 위치를 구분한다. 기존 OV-* 검토의 당시 출처·판정을 소급 수정하지 않는다.

## 승인·변경 경계

12건 모두 REVIEW_REQUIRED다. reviewer/decision/reason/reviewedAt=null, semanticEquivalenceApproved=false, applied=false이며 공식 매핑·권리 확인·공개 HOLD, rights UNKNOWN, publishable=false다. 실제 학습자 답·점수·합격·교육 효과는 관찰하지 않았다.

빈 검토표의 사람 판정란에 승인 문구를 넣어도 검사 결과의 승인으로 승격되지 않으며 검토 변경을 알린다. 실제 전문가 검토가 이뤄지면 별도 판정 기록과 근거를 수동 보존하고 새 검토판에서 검증해야 한다.

추가 workflow는 contents:read·5분 제한·기존 action SHA 핀을 사용한다. 기존 workflow/timeout/permissions·필수 검사·runner/결제 설정은 바꾸지 않는다. CI 결과는 실제 run/job/runner/steps로 별도 관찰하며 로컬 PASS를 원격 PASS로 전용하지 않는다. 원고·기존 검사·스키마·canonical·학습 evidence·main 병합·배포·운영 DB를 변경하지 않는다.
