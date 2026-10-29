# 원본 HTML 바이트·출처 재현 검증 (개발 전용)

## 검증 증거의 범위

이 폴더의 `manifest.json`은 원본 HTML 4개를 ChatGPT Library에서 **원시 파일 바이트 그대로** 확보하여 계산한 SHA-256·파일 크기를 기록합니다. 해당 HTML 원문은 권리 상태가 UNKNOWN이므로 **저장소에 복제·게시하지 않습니다**.

- 통합 교재 `SecurityLearning-Integrated-Handbook-24-Lessons-20261024.html`: 확인된 원본은 **v47**, `contentRevision=1.47-seven-track-domain-content-draft`. 저장소 `content/reused/handbook-v47/sql-join/source-values.json`의 `fixedRawFileSha256`와 대조합니다.
- 현황·원고 `SecurityLearning-Remaining-Concept-Lessons-and-Index-20261024.html`: C01 스냅샷의 출처 `libraryFileId`, `readTextSha256`, `sourceJsonPointer=/lessons/0`와 대조합니다.
- 요구·DB 루틴 원고 `SecurityLearning-Review-and-DB-Routine-Lessons-20261024.html`: C02 스냅샷 v15의 출처 기록과 대조합니다.
- 보안·관계형·OSI 원고 `SecurityLearning-Security-Relational-OSI-Lessons-20261024.html`: C14 스냅샷 v13의 출처 기록과 대조합니다.

### Windows 사용

원본 HTML 4개를 **본인이 관리하는 저장소 외부의 폴더**에, manifest에 명시된 정확한 파일명으로 보관합니다. 다음 명령은 읽기 전용이며 다운로드·네트워크 접근·승인 기록·DB 쓰기를 하지 않습니다.

```powershell
$repo = 'D:\SecurityLearning-Auto\runs\verify-pr145-rdf-isolated'
$sourceFolder = 'D:\SecurityLearning-OriginalSources' # 실제 보유 폴더로 변경
python -X utf8 -B -m unittest discover -s "$repo\tests" -p test_verify_original_library_sources.py -v
python -X utf8 -B "$repo\scripts\verify_original_library_sources.py" --root "$repo" --sources-dir "$sourceFolder"
```

`--raw-only`는 원본 바이트와 HTML 내 JSON만 검사하며, **저장소 출처 대조를 수행하지 않습니다**. 정식 인용 보고에는 `--raw-only` 없이 실행한 결과를 사용합니다.

### 검증하지 않은 것

1. 통합 교재의 이전 보존 버전 v7~v15에 대한 원본 HTML 원시 바이트
2. 302개 모듈의 과거 버전 엔티티와 **v47 원본** 사이의 동등성
3. 외부 Library의 현재 최신 버전이라는 주장 및 제3자 원본의 권리/라이선스
4. 공식 자격·개념 매핑, 교차 그래프 의미 승인, Canonical Authority, 운영 공개

원본 SHA가 일치해도 해당 파일이 과거 모든 버전과 같거나 실제 권리 승인을 받았다는 뜻은 아닙니다. `publicationDecision=HOLD`, `rightsStatus=UNKNOWN`, `canonicalWrites=0`, `learnerEvidenceWrites=0`을 유지합니다. GitHub Actions에는 원본 HTML이 없으므로 합성 회귀 테스트만 실행하며, 원본 바이트 실검증은 **사용자 제공 원본 파일이 있는 환경**에서 별도로 시행합니다.

## 통합 교재 이전 버전 증거 재고 (2026-10-29, 비승인)

`scripts/audit_historical_handbook_evidence.py`는 `content/drafts/info-process-engineer/*/source.snapshot*.json`의 **Git 추적 파일**을 열거하고, 스냅샷의 `entitiesSha256` 및 선언된 원본 `entityPointers`의 ID 일관성을 확인합니다. 결과는 스냅샷 무결성 검사일 뿐 원본 HTML 검증이 아닙니다.

확인된 스냅샷의 출처 버전 표기에는 v1~v5와 v7~v13, v15가 포함됩니다. **v14는 현재 해당 디렉터리의 추적 스냅샷에서 확인되지 않았습니다.** 버전 숫자는 스냅샷이 주장하는 통합 라이브러리 버전이며, 파일이 현재 라이브러리에서 실제 조회 가능하다는 뜻이 아닙니다.

```powershell
$root = 'D:\SecurityLearning-Auto\runs\verify-pr145-rdf-isolated'
python -X utf8 -B "$root\scripts\audit_historical_handbook_evidence.py" --root "$root"
python -X utf8 -B -m unittest discover -s "$root\tests" -p test_historical_handbook_evidence.py -v
```

v7~v15 중 실제 원시 HTML이 현재 접근 가능한 ChatGPT Library와 이 PR의 Git 추적 파일에서 확인된 것은 없습니다. 따라서 보고서의 `historicalRawVersionsVerified=0`과 버전별 `NOT_VERIFIED`는 **실행 실패가 아니라 증거 부재**를 나타냅니다. 향후 원본 HTML을 확보하면 출처 버전·원시 바이트 SHA 및 객체를 별도의 신뢰 가능한 근거에 연결해 검증해야 합니다. v47 파일 SHA를 과거 버전의 SHA로 전용해서는 안 됩니다. 학습 콘텐츠 공개·권리·Canonical Authority 게이트는 HOLD를 유지합니다.
