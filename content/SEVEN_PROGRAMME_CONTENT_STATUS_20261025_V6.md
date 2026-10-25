# 7개 과정 콘텐츠 현황 V6 — 2026-10-25

[현황 데이터](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.json) · [SW TA07 본문](drafts/sw-weakness/object-authorization/lesson.ko.md) · [재사용/ID 대장](drafts/sw-weakness/object-authorization/source-scope.json) · [실습](drafts/sw-weakness/object-authorization/lab.ko.md)

| 내부 과정 | 유형 | 독립 패키지 | 기존 후보 모듈 | 전체 완성 |
| --- | --- | ---: | ---: | --- |
| ISMS-P 인증심사원 | credential | 1 | 0 | 미완성 |
| CPPG 개인정보관리사 | credential | 1 | 0 | 미완성 |
| 정보보안기사 | credential | 1 | 0 | 미완성 |
| 정보보안산업기사 | credential | 1 | 0 | 미완성 |
| SW보안약점진단원 | program | 1 | 0 | 미완성 |
| 정보처리기사 | credential | 0 | 17 | 미완성 |
| 정보처리산업기사 | credential | 1 | 0 | 미완성 |

7과정=6 credential+1 program. 독립 패키지는 5→6, 전체 완성 과정은 0이다. 정보처리기사의 기존 17모듈과 독립 패키지 수를 합쳐 완성률로 표시하지 않는다.

새 SW 패키지는 기존 TA07의 목표3·본문3절·문항3/답안/해설·개념3을 재사용한다. 원고1개를 새로 집필했다고 세지 않는다. 새 보충 본문1절·문항/해설1쌍·카드4·워크시트 확장 실습1개와 새 합성 메모리 실행을 구분한다. TD07은 문맥/후속 읽기이며 두 번째 패키지가 아니다.

V1~V5·기존 교재14원고·5패키지/196엔티티/607관계의 고정 기록은 보존한다. 새 패키지는 30엔티티/119 PROPOSED 관계이며10개 기존 편집 ID를 재사용한다. 새로운 패키지라는 이유로 TA07 원고·문항·ID를 교재 전체의 새 고유 자산으로 더하지 않는다. 기존 5패키지와의 고유 ID 중복 여부는 검증 결과로 별도 보고한다.

이 현황은 고정 PR #118 HEAD 기반이다. 다른 병렬 Draft의 후속 보충 원고까지 통합했다는 뜻이 아니다. 공식 기준 판·공식 매핑·canonical ID·전문가·권리 확인·운영 공개 HOLD, 권리 UNKNOWN·publishable=false. 실제 애플리케이션 취약점 재현·HTTP·동시 철회·캐시는 NOT_RUN.
