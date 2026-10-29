# SecurityLearning: 과거 Parent Bundle 해시 7종의 증거 경계

## 이미 검증된 출처와 이번 추가 범위

- PR #145 고정 HEAD: `5818411334ca541498dbd9f950df77df3c65cad7`.
- PR #158 고정 HEAD: `76ce6c76c0f58ad3b6b9668e377ccc893efa25dc`.
- PR #158의 Windows 로컬 증거: `PASS_SCOPED_LINEAGE_NOT_CANONICAL`, 12개 단원/24 Git blobs, 기존 382→562 엔티티, 추가 180개, provenance 확장 179개 + 외부 Library 참조 1개.
- 이번 코드 `scripts/audit_historical_parent_bundle_hashes.py`는 **이미 검증된 #158 JSON 보고서를 재사용**하여 179개 확장 기록의 7개 부모 해시를 집계한다. 기존 24개 Git 검사를 불필요하게 반복하지 않는다.

| 선언 SHA-256 | 발생 수 | 단원 |
|---|---:|---|
| `685065be89fb2bea44feba8447ad62a41cb8b678252387ffb2b8825eb46a5bd1` | 43 | C08, C16 |
| `8d52bce241d5aabe61aee0400b6d6feb03d9bf52ce591bad2a0496524c723082` | 33 | C02, C03, C10, C11, C14, C15 |
| `8f6d61a0ccb5696d76fe8741a47c1375a354ac4d8224b236c0b58058efbf5a74` | 34 | C12, C13 |
| `928e56a0ccac334f698eda773e38bd02e46d41c03265a3427829baa48105839e` | 2 | C03 |
| `9f6d42c464af58c5719d57fea4d4d2c46036d3f040692a2938bfd4305e0ad39f` | 1 | C03 |
| `a4b572f1d142cb24e12241eb42f5cd56af7b0df265524ca027daca65b1d4ac91` | 32 | C09-A, C09-B |
| `e5ba7ccaacb78b43f7897ffc3ffe6aa4b5c0666d4cdfe686c0f6ddb3967f2ee9` | 34 | C03, C10 |
| **합계** | **179** | 7개 선언 해시 |

C03의 `editorial:objective:6085299c-5ff2-5dd2-9673-54732001031c`는 위 179개와 다른 Library HTML 출처 1개다. 해당 파일의 SHA/JSON pointer 대조 결과는 기존 #158의 댓글에 별도로 기록돼 있으며, Parent Bundle 7종의 결과에 합치지 않는다.

## 현재 Library 자료를 이용한 실증의 한계

현재 접근 가능한 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`은 **revision 1.47**의 자료이며, 전체 HTML SHA-256은 `dee7c40b6e467103de6152ad33a4e63eeb55e21eb625fb0199dddf990bc79c47`이다. 내장 JSON의 `audit.previousRevisionAudit`에는 과거 46개 revision의 감사 **메타데이터**가 포함된다. 그것은 이전 Bundle 원본의 저장된 바이트가 아니다. 현재 문서 안에 7개 SHA 문자열이 포함되어도 해시 일치 증거가 아니다.

검증기는 접근 가능한 HTML을 선택적으로 받아 **HTML 전체 바이트, 내장 script 텍스트, 정렬된 JSON**의 SHA-256을 독립 계산하고, 선언된 7개 SHA와 일치하는 후보를 찾아낸다. 실제 해시가 일치하더라도 어떤 직렬화 계약의 어떤 Library versionId인지를 별도 확정하지 않았으면 `DIGEST_MATCH_CANDIDATE_LINEAGE_UNPROVEN`만 기록한다. 과거 원본이 없으면 모든 7개 그룹은 `HISTORICAL_PARENT_BYTES_NOT_VERIFIED`.

## 재현 명령 — Windows PowerShell 7 / Python 3.12

새 PR 정확한 HEAD의 격리 체크아웃에서 실행한다. 아래 기존 #158 결과는 사용자 Windows 로컬에 생성돼 있다.

```powershell
$lineage='D:\SecurityLearning-Auto\runs\verify-pr158-snapshot-lineage-20261029-172732-339\lineage-output\snapshot-lineage-evidence.json'
$py='C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
& $py -m unittest discover -s tests -p test_historical_parent_bundle_hashes.py -v
& $py scripts/audit_historical_parent_bundle_hashes.py --lineage $lineage --check-only
& $py scripts/audit_historical_parent_bundle_hashes.py --lineage $lineage --out 'D:\SecurityLearning-Auto\runs\historical-parent-7-fresh'
```

원본 과거 HTML이 **실제로 별도 확보**된 경우에만 `--bundle <파일 경로>`를 추가할 수 있다. 현재 문서의 revision 이력만으로 역사적 바이트를 재구성하거나 생성해서는 안 된다. `--out`은 존재하지 않는 새 외부 폴더.

결과는 `historical-parent-hash-inventory.json`과 `historical-parent-hash-inventory.ko.md`. 사전검사와 원본 감사의 최종 성공 판정은 `PASS_SCOPED_PARENT_INVENTORY_EXTERNAL_BYTES_HOLD`, **과거 원본 바이트 검증 수는 0/7**이다.

## 제한과 승인 경계

- 집계 성공은 선언된 parent SHA-256이 실제 과거 파일로 검증됐다는 뜻이 아니다.
- 과거 버전 원본 바이트, 해시 직렬화 계약, 연결되는 Library versionId·생성 시점이 필요하다.
- 원본 ID 수정, 최신 버전 자동 원본 지정, 파일 덮어쓰기, Git 강제 Push, 운영 DB/Evidence 변경, PR 병합, 배포 없음.
- 권리 `UNKNOWN`, Canonical Authority `HOLD`, 공개 `HOLD`, 원격 CI `NOT_VERIFIED`; 허위 전문가 승인 없음.
- 새 Git 관리 코드의 Windows 실데이터 실행 전까지 새 PR의 로컬 실검증은 `NOT_RUN`으로 유지한다.
