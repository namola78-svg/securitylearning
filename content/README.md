# 학습 콘텐츠 편집 초안

이 디렉터리는 실제 교재 집필을 위한 편집 원고다. 앱용 SYNTHETIC fixture나 canonical 온톨로지를 대체하지 않는다. 현재 main에는 별도 집필 파일 규약이 없어, 기존 `CANONICAL_DATA_MODEL.md`의 learning_content/question/explanation/practical_exercise 구분과 `CONTENT_RIGHTS_GATE.md`의 개별 권리 메타데이터를 따르는 추가 구조를 제안한다.

- [C02 모듈 메타데이터](drafts/info-process-engineer/c02/module.json)
- [C02 학습 본문](drafts/info-process-engineer/c02/lesson.ko.md)
- [C02 연습문제·실습](drafts/info-process-engineer/c02/practice.ko.json)
- [C02 정답·해설·실습 평가](drafts/info-process-engineer/c02/answers.ko.md)
- [기존 원고 재사용 및 검토 인계](drafts/info-process-engineer/c02/AUTHORING_REVIEW.md)

- [C03 모듈 메타데이터](drafts/info-process-engineer/c03/module.json)
- [C03 학습 본문](drafts/info-process-engineer/c03/lesson.ko.md)
- [C03 연습문제·실습](drafts/info-process-engineer/c03/practice.ko.json)
- [C03 정답·해설·실습 평가](drafts/info-process-engineer/c03/answers.ko.md)
- [C03 기존 원고 재사용 및 검토 인계](drafts/info-process-engineer/c03/AUTHORING_REVIEW.md)

읽기 순서는 C02 요구사항 검토 → C03 분석모델 검토를 권한다. 편집상의 학습 순서이며 승인된 온톨로지 선행 관계나 공식 출제범위의 동등성을 뜻하지 않는다. 두 모듈은 기존 원고를 이어서 구성했으며 신규 단원으로 중복 집계하지 않는다.

본문과 문항은 독자 집필한 교육 자료이며, 가상 사례만 SYNTHETIC이다. 공식 문항·기출문제·공식 교재가 아니다. `ORIGINAL_EDITORIAL_DRAFT`는 집필 성격만 표현하며 기존 DTO의 dataset lane이나 승인 enum에 새 값을 추가하지 않는다.

모든 파일은 편집 검토 전용이다. 앱/API/검색/학습 evidence/RDF/운영 DB가 이 디렉터리를 읽도록 연결하지 않았다. `publishable=false`, 권리 UNKNOWN, 전문가·canonical·공식 매핑 승인 및 공개 HOLD를 유지한다. 작성자의 독창성 진술도 재이용 허가 증거를 대신하지 않는다.

후속 트랙은 독립 programmeId·버전·원천 위치·매핑 검토를 갖춰 추가한다. 동일 제목이나 이 모듈의 존재만으로 다른 6개 트랙과 연결하지 않는다.

