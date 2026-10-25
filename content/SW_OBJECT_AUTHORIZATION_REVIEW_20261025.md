# SW보안약점진단원 첫 독립 패키지 — TA07 객체별 인가 검토

[본문](drafts/sw-weakness/object-authorization/lesson.ko.md) · [문제/실습](drafts/sw-weakness/object-authorization/practice.ko.json) · [정답/해설](drafts/sw-weakness/object-authorization/answers.ko.md) · [카드](drafts/sw-weakness/object-authorization/flashcards.ko.json) · [합성 실습](drafts/sw-weakness/object-authorization/lab.ko.md) · [온톨로지 후보](drafts/sw-weakness/object-authorization/ontology-candidates.ko.md) · [검증 근거](validation/evidence/sw-object-authorization/README.md) · [현황 V6](SEVEN_PROGRAMME_CONTENT_STATUS_20261025_V6.md)

PR #118 고정 HEAD `6d436e3ad66e4688994bd555a11539530c5c7296` 위의 별도 Draft 제안이다. 선행 Draft/main은 병합하지 않는다. 최신 교재 전체를 재독하거나 다른 병렬 Draft를 통합한 것이 아니다.

기존 교재 v47의 고정 저장소 JSON/원고에서 TA07의 원고·3목표·3본문 절·3문항/답안/해설·3개념을 재사용한다. 원고/목표/문항/개념10개 기존 편집 ID를 보존하며, 원래 NOT_REVIEWED·NOT_RUN 및 C14/CAP 과거 실행 관련 scope/sourcePins도 source-scope.json에 그대로 기록한다. 사용자가 지목한 PR #114 고정 원고와 이번 기반의 원고 blob이 `657c741fc2d670e8387cb5b5f43c20e246e3f5ef`로 같음을 대조했다.

새 독립 편집 패키지1개는 기존 원고를 새로 집필했다는 뜻이 아니다. 새로 추가한 것은 보충 본문1절·보충 문항/해설1쌍·카드4·워크시트 확장 실습1개·메모리 모델/회귀 검사다. 원래3문항의 해설에 부여한 새 wrapper ID는 새 해설 원문 집필로 세지 않는다. 패키지30엔티티 중10개 ID를 재사용하고20개 편집 구성 ID를 추가한다. 관계119개는 모두 PROPOSED이며 공식/canonical 관계 수가 아니다.

G1 소유자/G2 현재 검토자는 허용, G3 다른 문서 소유자/G4 과거 검토자는 거절이다. G4에는 요청 문서 소유권도 현재 배정도 없다는 전제가 필요하다. 검토자 배정만 철회해도 소유권이 남는 계정은 이 가상 OR 규칙에서 허용된다. 직렬 요청 간 철회 반영과 인가/본문 읽기 사이 동시 철회, 실제 캐시·복제본은 구별한다.

원문 TA07의 의사코드는 실제 실행하지 않았다. 별도 합성 모델에서 인증된 세션 fixture와 현재 정책 fixture를 사용하고, 클라이언트 is_owner/user_id를 인가 원천으로 쓰지 않는다. 정상·거절·정책 오류·철회 시 본문 접근 수를 비교하며 인가 누락 대조군은 의도적 교육 코드다. 이를 실제 제품의 취약점 재현 성공으로 보고하지 않는다.

TD07은 원형/값 해시를 보존한 후속 읽기다. 메타데이터 통과와 파일 내용·안전성 판정을 구별하되 이번 패키지의 두 번째 단원·새 실행·완성 범위로 세지 않는다. 공식 선수/동등 관계도 부여하지 않는다.

다른5개 패키지와 동일 format/formatRevision·objectives/concepts/scenarioEvidence/files/entities/relations/assetReviewRecords 및 unscored practice 구조를 사용한다. 신규 과정 전용 PROPOSED schema에서 programme ID/type, V6 현황, 카드 프로필만 조정하고 기존 schema/lock/검증기를 덮어쓰지 않는다. 원본 자료의 NOT_REVIEWED와 패키지 연결의 PROPOSED는 다른 상태다.

현황은 기존 V1~V5를 고치지 않고 V6로 추가한다. 독립 패키지 보유 과정6개, 정보처리기사 후보17모듈, 전체 완성 과정0을 유지한다. SW보안약점진단원은 내부 program이며 국가기술자격으로 재분류하지 않는다.

공식 기준 판/범위·officialMappings=[]·canonicalId/canonicalRelationId=null·전문가/권리/공개 HOLD·rightsStatus=UNKNOWN·reviewer/decision=null·publishable=false를 유지한다. 원형의 권리 UNKNOWN을 독자 작성 진술이나 구조 PASS로 승인하지 않는다. 운영 DB/실제 계정/권한·학습 evidence·배포·필수 검사/runner/결제 설정 변경은 없다.
