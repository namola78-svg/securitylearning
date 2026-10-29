# Editorial ID와 3개 named graph 감사 (비권위 후보)

기준 PR: #141 HEAD a235fecd4ae3bdef25bc8a4300f33ba0663e8db5, #145 HEAD 5818411334ca541498dbd9f950df77df3c65cad7. 이 Draft PR은 기존 브랜치와 원본 콘텐츠를 병합·수정하지 않는다.

## 기존 성공 증거와 이번 신규 코드 구분

사용자가 제공한 2026-10-29 14:54–14:58 KST 로컬 로그에는 이전 별도 실행본의 PASS_SCOPED_NOT_CANONICAL, trackedEditorialIdAudit=PASS_SCOPED, threeGraphSHACL=PASS_SCOPED가 기록되어 있다. 이 **과거 기록은 이번 Git 관리 신규 스크립트의 실행 성공이나 원격 CI 성공이 아니다.** 로컬 원본: D:\SecurityLearning-Auto\runs\extended-audit-resume-20261029-145434-974\summary.json. 실제 N-Quads 입력과 SHACL 결과는 별도의 이전 실행 폴더에 보존되어 있으며 Git에 복제하지 않는다.

## 보존 및 검사 범위

- 8개 독립 학습 패키지, 7개 과정, 303개 엔티티·911개 관계의 스코프 내 중복·참조·권한 HOLD 검증.
- C02의 정확히 13개 원본 해설 ID(Q1-EXPLANATION~Q11-EXPLANATION, EX1-EXPLANATION, EX2-EXPLANATION)를 explanation/sourceAssetId 일치 조건에서만 수용. 해당 ID는 Canonical ID가 아니다.
- Git 추적 content 영역의 JSON 파일 중 직접 entities 배열의 editorial: ID 출현을 인벤토리화. 다른 컨테이너에서 중복 출현한 것은 재사용 후보로만 보고하며 의미적 충돌이나 승격으로 확정하지 않는다. 중첩 JSON, Markdown, TypeScript, DB, Git 외부 소스에 대한 전체 고유성 주장은 금지.
- PR #141의 편집 RDF + 비권위 JOIN 선언 RDF와 PR #145의 C02 RDF를 별도의 세 named graph로 유지. 원본 N-Quads SHA 대조, 재파싱/동형성, default graph 비움, graph별 SHACL, 선언 참조 33건, C02 엔티티 53개, owl:sameAs/의미 관계 승격 거부.
- 공식 출처/라이선스, Canonical Authority, Evidence, 운영 공개는 별도 HOLD. 전문가 승인은 비공개 개발의 필수 선행조건이 아니며 허위 승인 기록도 금지.

## Windows PowerShell 재현 절차

이 PR의 별도 체크아웃, 원래 #141/#145의 정확한 고정 HEAD 체크아웃, 아래 외부 검증 증거 폴더와 Python 3.12 가상환경이 필요하다. 예시의 auditRepo 경로는 실제 체크아웃 위치로 대체하고 out은 아직 존재하지 않는 폴더를 사용한다.

    $source = 'D:\SecurityLearning-Auto\runs\extended-ontology-audit-20261029-144246-066'
    $python = "$source\audit-venv-py312\Scripts\python.exe"
    $auditRepo = 'D:\SecurityLearning-Auto\checkout-editorial-audit'
    $out = 'D:\SecurityLearning-Auto\runs\editorial-audit-repro-new-001'
    & $python "$auditRepo\scripts\audit_editorial_three_graph_candidate.py" `
      --pr141-root "$source\isolated-pr141-lf" `
      --pr145-root "$source\isolated-pr145-lf" `
      --pr141-evidence "$source\pr141-combined-output" `
      --c02-evidence "$source\pr145-c02-output" `
      --out $out

    Push-Location $auditRepo
    & $python -m unittest discover -s tests -p 'test_editorial_three_graph_candidate.py' -v
    Pop-Location

이 재현은 승인/배포/학습자 DB 변경을 수행하지 않으며, 새 스크립트의 실제 검증 성공 여부는 실행 로그로 별도 판단한다. 원격 GitHub Actions steps=[]는 검사 실행 NOT_RUN으로 구분한다.

## 결과물 및 제한

- editorial-id-candidates.json: 추적된 콘텐츠 JSON의 직접 정의와 재사용 후보/미분류 컨테이너
- combined-three-graphs.nq: 격리된 그래프의 단순 결합
- three-graph-validation.json: SHACL·출처·그래프 격리 판정
- summary.json: PASS_SCOPED_NOT_CANONICAL 또는 HOLD

이 과정은 저장소 전체 Canonical 고유성, 의미적 동일성, 공식 출처, 권리 적격성, 운영 공개를 승인하지 않는다.
