# P2 12건 원본 텍스트·출처 locator·관계 문맥 감사

**범위:** SecurityLearning PR #155에서 원본 대조 통과 후에도 `P2_UNRESOLVED_SOURCE_DIFFERENCE_HOLD` 상태인 12개 Editorial ID만 분석한다.

## 입력 및 출처 경계
- PR #145 **정확한 HEAD**: `5818411334ca541498dbd9f950df77df3c65cad7`, Git 추적 파일이 변경되지 않은 체크아웃.
- PR #155 로컬 산출물: `D:\SecurityLearning-Auto\runs\p1p2-boundary-pr155-20261029-162258-886\report\p1p2-semantic-boundary.json`.
- 상기 보고서가 `PASS_SCOPED_EVIDENCE_REVIEW_NOT_CANONICAL`이고 P1 38/P2 12, 총 50건일 때만 P2 12건을 원본과 다시 대조한다.

## 구현된 비교
- P2 각 ID의 JSON Pointer가 실제 `content/**/*.json`의 같은 ID와 `kind`를 가리키는지 확인하고 정규화 엔티티 SHA-256·sourceAssetId·sourceEntityId·locator가 이전 증거와 일치하는지 검증한다.
- 원본 엔티티의 labelKo/titleKo/text/question/description 등 **실제로 존재하는** 텍스트 필드의 정규화 해시와 제한된 미리보기를 비교한다.
- 각 문서에 보존된 `relations[]`에서 해당 ID가 source/target에 등장하는 관계의 종류·방향·대상 목록을 대조한다. 다른 문서가 `relations[]`를 제공하지 않으면 해당 차이를 임의로 채우지 않는다.
- JSON Pointer가 검증 가능한 파일에만 원본 파일 SHA와 참조 값 SHA를 남긴다. Markdown fragment/누락된 locator/파일 접근 불가/잘못된 pointer는 **명시적인 미해결 상태**로 보존하며, 출처 원문 확인 PASS로 격상하지 않는다.
- 모든 결과의 상태는 `HOLD_NOT_CANONICAL`, `confirmedDefects=NOT_DETERMINED`, `confirmedSemanticEquivalences=0`.

## 재현 (PowerShell 7 / Python 3.12)

PR의 새 스크립트를 정확한 HEAD의 격리 체크아웃에서 실행해야 한다. 아래 `$scriptRoot`는 해당 checkout 디렉터리다.

```powershell
$source = 'D:\SecurityLearning-Auto\runs\extended-ontology-audit-20261029-144246-066\isolated-pr145-lf'
$prior = 'D:\SecurityLearning-Auto\runs\p1p2-boundary-pr155-20261029-162258-886\report\p1p2-semantic-boundary.json'
$scriptRoot = 'D:\SecurityLearning-Auto\checkout-p2-audit'
$python = 'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
$target = 'D:\SecurityLearning-Auto\runs\p2-source-audit-new'

& $python "$scriptRoot\scripts\audit_p2_source_semantics.py" --root $source --report $prior --check-only
& $python -m unittest discover -s "$scriptRoot\tests" -p test_p2_source_semantics.py -v
& $python "$scriptRoot\scripts\audit_p2_source_semantics.py" --root $source --report $prior --out $target
```

`--out`은 존재하지 않는 원본 체크아웃 외부 경로여야 한다. 보고서 `p2-source-semantic-dossier.json`과 `p2-source-semantic-report.ko.md`를 생성한다.

## 검증 상태

작성 시점의 **신규 Git 관리 코드에 대한 실제 PR checkout 실행: NOT_RUN**. 별도로 작성한 합성 회귀 로직의 12건 단위 테스트는 통과했지만, 실제 12개 원본 ID의 검사 성공으로 해석할 수 없다.

원본 ID·관계·권리·공식 매핑·Canonical Authority·학습자 Evidence·운영 공개는 변경하지 않는다. 외부 전문가 승인 단계는 비공개 콘텐츠·온톨로지 개발의 필수 게이트가 아니다. 원격 CI가 `steps=[]`이면 기술검사 NOT_RUN으로 기록한다.
