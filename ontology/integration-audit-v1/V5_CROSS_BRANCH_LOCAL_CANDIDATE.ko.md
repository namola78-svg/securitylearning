# SecurityLearning V5 — 교차 분기 출처 계약 로컬 후보

이 문서는 PR #170 (`2fdc4d28f11ca619463915d46009602494eff53a`)의 정확한 트리를
부모로 하는 **로컬 전용 단일 Git 커밋**과 동봉된 V5 JSON 계약의 설명입니다.

- PR #175 회귀 파일 1개, PR #167→#176에서 검증된 보안·정책 파일 8개를 exact Git blob으로 적용했습니다.
- `.gitattributes`는 #170의 `* -text` 바이트가 이미 #176과 같으므로 **재작성하지 않습니다**.
- V2 변경 8개·V3 변경 1개, 역사적 1,179개 Pin과 Scheduling의 1,230개 Pin은 원형을 보존합니다.
- 이 커밋은 #161/#167/#170/#175/#176의 **실제 history merge가 아닙니다**.
- V2/V3 기존 exact-delta 검증기를 새 커밋에 실행해서 기존 PASS를 승계하지 않습니다.
- 원격 GitHub Actions는 BILLING_GATE_HOLD, 기존 legacy Pin gate는 HOLD 상태입니다.

새 HEAD에 대한 70개 회귀, `test_*integrity.py` 전체, Full Schema, Editorial Aggregate는
로컬 Docker CPython 3.12에서 **별도 재실행**하기 전까지 `NOT_RUN`입니다.
검증 후 요약 및 SHA-256 영수증은 저장소 외부의 전용 보고서 폴더에 보관합니다.

권리 `UNKNOWN`, Canonical/의미·공식 매핑·공개 `HOLD`, `publishable=false`,
운영 DB·학습자 Evidence 쓰기 0, 원본/원격 PR 변경 0을 유지합니다.
