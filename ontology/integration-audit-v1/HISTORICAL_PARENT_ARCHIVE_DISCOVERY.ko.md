# SecurityLearning 과거 Bundle 파일 후보 탐색 (ZIP 포함)

## 목적과 검증된 기준

- 기존 PR #158: 12쌍 / 24 Git blob, 기존 382→562 엔티티, 새 180개, `PASS_SCOPED_LINEAGE_NOT_CANONICAL` (Windows 검증 완료).
- 기존 PR #163 HEAD `d875a0f2e8940e0fe618cd8eb839d869b95711f4`: 179개 확장 provenance, 부모 선언 SHA-256 7그룹, `PASS_SCOPED_PARENT_INVENTORY_EXTERNAL_BYTES_HOLD` (Windows 회귀 16/16 및 선언 집계 통과).
- 과거 실물 Bundle SHA 검증: **0/7**. 이 PR에서는 자동 승격·승인을 금지한다.

현재 라이브러리의 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`은 내장 Bundle revision `1.47`이고, 이전 revision 기록은 **감사 메타데이터**일 뿐 당시의 실제 파일 바이트가 아니다. Google Drive에서 관련 이름을 검색했지만 일치하는 파일이 확인되지 않았고, GitHub 기본 브랜치 파일 검색에서도 별도 과거 HTML 백업이 확인되지 않았다. 검색 실패로 전체 보관 파일이 없다고 단정하지 않는다.

## 신규 구현

`scripts/audit_parent_archive_candidates.py`는 실제 PR #163 보고서 `historical-parent-hash-inventory.json`의 고정 SHA/건수/미검증 상태를 먼저 확인한다. **사용자가 명시적으로 지정한 폴더 또는 파일**의 `.html`, `.htm`, `.json`, `.zip`만 읽는다. ZIP은 압축 해제 없이 안전한 멤버를 처리한다.

- 전체 파일 SHA-256
- HTML `script#editorial-learning-bundle` 원본 텍스트 SHA-256
- HTML 내장 Bundle JSON 정규화 SHA-256
- 독립 JSON 파일 정규화 SHA-256

해시가 일치해도 `DIGEST_MATCH_CANDIDATE_LINEAGE_UNVERIFIED`이다. Library 파일 버전 ID·직렬화 계약·원본 생성 이력 없이는 역사적 부모 파일 진본성 또는 Canonical Authority를 승인하지 않는다.

제한: 기본 파일 개수 3,000, 파일당 64 MiB, ZIP 전체 비압축 128 MiB, 멤버당 32 MiB, ZIP 항목 3,000. 제한 초과·경로 탈출·위험한 ZIP·잘못된 입력 계약은 **HOLD**. 검사 경로 밖 파일의 부재를 주장하지 않는다.

## 2026-10-29 SOURCE_FILE_TOO_LARGE 실행 HOLD 후속: 경계 보존형 부분 검색

기존 Windows 사용자 실행에서 PR #164 회귀 17/17 PASS 후 실제 `Downloads` 검색 중 `SOURCE_FILE_TOO_LARGE`가 발생해 **원본 검색은 HOLD**였다. 이것은 원본 콘텐츠 결함이나 SHA 불일치가 아니라 명시적 제한(파일당 **64 MiB**)을 넘는 입력의 존재를 뜻한다. 기존 진단은 해당 파일을 특정하지 못했다.

검사기는 기본적으로 큰 파일을 만나면 `SOURCE_FILE_TOO_LARGE: path=...; size_bytes=...; limit_bytes=...`로 **HOLD**를 유지한다. 사용자가 명시적으로 `--report-oversize`를 지정한 경우에만 파일을 열지 않고 스킵한 목록(`skippedOversizedFiles`: 경로·실제 크기·상한)을 보고서에 기록한다. 하나라도 스킵했으면 결과는 `PASS_SCOPED_ARCHIVE_SEARCH_PARTIAL_EXTERNAL_BYTES_HOLD`이며 **`inputCoverageComplete=false`**, `historicalParentGroupsVerified=0`이다. 미검사 파일이 남았기 때문에 다른 후보에서 SHA가 발견되지 않더라도 전체 폴더 무일치라고 판정할 수 없다.

```powershell
# 다음 예시는 Python 진입점: 실제 실행은 정확한 PR HEAD의 분리 checkout에서 수행
& $python scripts/audit_parent_archive_candidates.py --inventory $inventory --root "$env:USERPROFILE\Downloads" --report-oversize --out 'D:\SecurityLearning-Auto\runs\parent-archive-partial-fresh'
```

건너뛴 특정 파일이 과거 원본 후보라면 그 파일 경로만 대상으로 **별도 크기 제한을 명시적으로 설계**해 조사한다. 조용한 스킵이나 큰 제한의 무단 상향은 하지 않는다. 새 부정 회귀는 17개에서 **21개**로 확장됐고, 이 PR의 새 Git HEAD에서 실제 Windows 재실행은 아직 `NOT_RUN`으로 기록한다.

## Windows PowerShell 재현

PR #163의 사용자 로컬 결과:

```powershell
$inventory = 'D:\SecurityLearning-Auto\runs\verify-pr163-seven-parent-20261029-175224-811\report\historical-parent-hash-inventory.json'
$python = 'C:\Users\user\AppData\Local\Programs\Python\Python312\python.exe'
# 새 PR의 정확한 HEAD에서 격리 체크아웃 후 실행.
& $python -m unittest discover -s tests -p test_parent_archive_candidates.py -v
& $python scripts/audit_parent_archive_candidates.py --inventory $inventory --root "$env:USERPROFILE\Downloads" --check-only
& $python scripts/audit_parent_archive_candidates.py --inventory $inventory --root "$env:USERPROFILE\Downloads" --out 'D:\SecurityLearning-Auto\runs\parent-archive-scan-new'
```

`--out`은 입력 인벤토리와 검사 루트 외부의 새 경로여야 한다. 폴더의 스캔 용량에 따라 `--max-files`를 엄격하게 조정할 수 있고, `--root`를 반복하여 사용자가 관리하는 백업 폴더만 지정할 수 있다. 드라이브 루트나 전체 개발 worktree를 무제한 스캔하지 않는다.

출력 `parent-archive-candidates.json`의 `matchingDigestCandidates`는 후속 수동 출처 계보 검증 후보이며, `historicalParentGroupsVerified`는 계속 **0**이다. 파일이 없거나 발견되지 않아도 확인되지 않은 보관 영역이 있으므로 완료를 뜻하지 않는다.

## 안전성 / 실행 상태

- 새 코드 및 합성 테스트: 별도 개발 환경에서 유사 로직 17/17 통과; **이 PR Git HEAD에서 사용자 Windows 원본 실행은 NOT_RUN**이며 GitHub Actions 원격 CI도 NOT_VERIFIED.
- 파일 조회 및 해시 계산만 수행. 저장되는 것은 지정된 새 보고서와 실행 로그이며 원본 파일과 기존 Git worktree를 수정하지 않는다.
- 기존 ID, source snapshot, 장부, 권리, 교육 콘텐츠, Canonical Authority, 배포/공개 게이트를 유지한다. 전문가 승인을 허위 표기하지 않으며 별도의 사람 검토를 필수 차단 조건으로 만들지 않는다.
