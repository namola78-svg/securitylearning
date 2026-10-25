# SELECT 읽기 보충 — 현재 검증 근거

신규 보충 원고·37엔티티/111관계·별도3문서·메모리6 SELECT와 기존 고정 검증 보존을 확인한다.

- `new-regressions.txt`: 새9회귀 PASS. 부모 자료 변경, 공식/canonical 승격, 해설/목표 연결 단절, 잘못된 괄호·정렬 기대값·쓰기 문장 거부.
- `preserved-*-regressions.txt`: 기존124회귀 PASS. 전체573/650콘텐츠 회귀의 재실행은 아니다.
- `preserved-schema-handoff.json`: 기존5패키지11문서/32승격 변형·검토표의 원형 대조 PASS.
- `combined-gates.json`: 기존 필수5개/정식71문서 PASS.
- `validation-summary.json`: 현재 범위별 요약. 새3문서와 기존71/11문서는 범위를 구분한다.
- `input-preservation.json`: 부모978blob 중 로컬 복원477개 SHA 일치·변경0. 전체 원격 tree 보존은 제출 PR에서 대조한다.

관계 PROPOSED·권리 UNKNOWN·전문가/공식 매핑/권리 확인/공개 HOLD·publishable=false. 실제 장비/인가·운영 DB·제품/브라우저·SHACL/RDF·학습자 성취는 검증하지 않았다.
