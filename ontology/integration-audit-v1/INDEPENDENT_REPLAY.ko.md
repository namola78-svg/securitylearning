# PR #150 독립 3-Graph 재현 실행기

기존 `audit_editorial_three_graph_candidate.py` 및 과거 성공 기록은 변경하지 않는다. 이 실행기는 PR #141 / #145의 **정확한 40자리 고정 HEAD**를 각각 새로운 Git checkout으로 가져와 RDF 생성·SHACL 실행을 다시 수행하고, 생성 직후의 임시 증거만 PR #150 감사기에 전달한다. 사용자 PC의 `D:\SecurityLearning-Auto\runs` 경로, 역사적 ZIP, 이전 N-Quads/JSON 결과는 읽지 않는다.

## 사전조건 및 실행 (Windows PowerShell)

Git 원격 접근 가능, CPython **3.12**, `git`, 인터넷을 통한 초기 clone 및 미리 설치된 **rdflib 7.1.4**, **pyshacl 0.30.1**, **jsonschema 4.25.1**가 필요하다. 버전이 다르거나 패키지가 없으면 자동 설치하거나 폴백하지 않고 실패한다. 독립 가상환경을 만들고 PR #141의 `ontology/editorial-rdf-v1/requirements.lock` 및 #145의 검증된 의존성 명세에 맞춰 설치·검증하라. 두 고정 버전을 임의 갱신하지 않는다.

```powershell
$repo = 'D:\SecurityLearning-PR150-Replay'
$python = 'C:\Python312\python.exe' # 실제 검증된 Python 3.12 실행 파일로 변경
& $python -m pip show rdflib pyshacl jsonschema
& $python "$repo\scripts\replay_editorial_three_graph_independent.py" --out "$env:TEMP\sl-pr150-replay-new-001"
& $python -m unittest discover -s "$repo\tests" -p 'test_editorial_three_graph_replay.py' -v
```

`--out`은 **존재하지 않는 새 경로**여야 한다. 현재 리포지토리 밖에 작성한다. 코드 실행 전에 의존성/버전과 Git 존재를 확인하고, 정확히 #141 `a235fecd4ae3bdef25bc8a4300f33ba0663e8db5`, #145 `5818411334ca541498dbd9f950df77df3c65cad7`를 분리된 임시 디렉터리에 detached checkout한다. `core.autocrlf=false`와 LF 설정을 사용하고 실제 HEAD 및 tracked-clean 상태를 검사한다.

1. #141 `scripts/editorial_rdf_combined.py --output <새 임시 디렉터리>`가 `combined-validation.json` 및 `combined.nq`를 재생성한다. 소스 고정 바이트·선언 graph·명시적 GRAPH 조회 등은 원래 검증기가 검사한다.
2. #145 `scripts/validate_c02_standards.py --root <고정 checkout> --output <새 임시 디렉터리>`가 `result.json`과 `projection.nq`를 재생성한다. Draft 2020-12, C02 원본 SHA, SHACL 및 권리 HOLD는 원래 검증기가 검사한다.
3. 위 단계가 모두 exit 0, PASS_SCOPED일 때에만 기존 #150 `audit_editorial_three_graph_candidate.py`에 이 새 증거와 두 checkout 경로를 전달한다. 감사기는 303개 ID/911개 관계, 13개 로컬 ID, 3개 named graph의 독립 SHACL 및 선언 참조 33건을 다시 검사한다.

종료 코드 0은 `PASS_SCOPED_NOT_CANONICAL`일 때만 허용하며, 나머지는 1이다. `independent-replay.json` 및 기존 감사기의 `audit/summary.json`, `audit/three-graph-validation.json`과 `audit/combined-three-graphs.nq`에 신규 실행 결과가 기록된다. 임시 입력 생성물은 실행 종료 시 삭제되므로 원본 N-Quads 증빙을 장기 보관해야 한다면 별도 보안 정책에 따라 신규 실행 시점에 보존 경로를 확장하되, 과거 증거를 재사용하지 말아야 한다.

## 검증 상태 및 경계

- PR #150의 기존 Windows 성공 기록: **기존 로컬 PASS_SCOPED**, 변경 없음.
- 새 실행기의 단일 프로세스 PS8 실행: **NOT_VERIFIED** (`exit=-1`). 단, 아래 PS9 단계별 독립 프로세스 검증은 **PASS_SCOPED_STAGEWISE_INDEPENDENT_3GRAPH**.
- 원격 GitHub Actions: **HOLD** (확인된 12개 Job 모두 runner_id=0, steps=0; 사용자 확인 사용 한도 초과).
- 회귀검사 6개는 PS8/PS9 독립 재현과 별개이며, 신규 사용자 로컬 PS9 실행으로 전체 RDF 재현 성공이 별도로 확인됐다.

이 코드는 Canonical Authority/DB/Evidence를 변경하지 않는다. 권리 상태 UNKNOWN, Canonical/공식 매핑/공개 HOLD, publishable=false가 계속 적용된다. 운영 배포나 기존 PR·main 병합은 하지 않는다.

## 단계별 독립 재현: 검증된 Windows 경로 (2026-10-30)

단일 프로세스로 clone·생성·감사를 감싸는 기존 Python 실행기는 Windows PS8에서 `exit=-1`, 출력 없이 중단됐다. 이것을 RDF/SHACL 실패나 프로덕션 코드 실패로 해석하지 않는다. 같은 고정 입력과 원래 생성기·감사기를 **각각 별도 OS 프로세스**로 실행한 PS9에서는 새 증거로 전체 감사가 성공했다. 이 절차는 기존 Python 실행기를 대체하거나 파일을 변경하지 않는다.

아래는 PS9에서 검증한 실행 순서를 저장소 파일만으로 재현하기 위한 명령이다. 사전에 **Python 3.12 격리 환경**에 `rdflib==7.1.4`, `pyshacl==0.30.1`, `jsonschema==4.25.1`가 설치돼 있고 PR #141의 `requirements.lock` 전체 고정 해시가 확인돼 있어야 한다. `$python`과 `$runner`는 실제 경로로 지정한다. 실행 결과 디렉터리는 항상 새로 생성한다. 모든 클론은 독립 detached checkout이고, 기존 생성 N-Quads/JSON을 입력으로 받지 않는다.

```powershell
$ErrorActionPreference = 'Stop'
$python = 'C:\<existing-pinned-py312-venv>\Scripts\python.exe'
$runner = 'C:\<clean-pr169-checkout>'
$pr141 = 'a235fecd4ae3bdef25bc8a4300f33ba0663e8db5'
$pr145 = '5818411334ca541498dbd9f950df77df3c65cad7'
$root = Join-Path $env:TEMP ('sl-independent-3graph-' + [guid]::NewGuid().ToString('N'))
$source141 = Join-Path $root 'pr141'
$source145 = Join-Path $root 'pr145'
$e141 = Join-Path $root 'evidence141'
$e145 = Join-Path $root 'evidence145'
$audit = Join-Path $root 'audit'
New-Item -ItemType Directory -Path $root -ErrorAction Stop | Out-Null

function Checkout-Pinned([string]$dir, [string]$sha) {
    & git clone --quiet --no-checkout 'https://github.com/namola78-svg/securitylearning.git' $dir
    if ($LASTEXITCODE -ne 0) { throw 'CLONE_FAILED' }
    & git -C $dir config core.autocrlf false
    & git -C $dir config core.eol lf
    & git -C $dir checkout --quiet --detach $sha
    if ($LASTEXITCODE -ne 0) { throw 'DETACHED_CHECKOUT_FAILED' }
    if ((& git -C $dir rev-parse HEAD).Trim() -cne $sha) { throw 'PINNED_HEAD_MISMATCH' }
    if ((& git -C $dir status --porcelain --untracked-files=no).Length) { throw 'PINNED_SOURCE_DIRTY' }
}
function Run-Pinned([string]$cwd, [string]$script, [string[]]$arguments) {
    Push-Location $cwd
    try {
        & $python -X utf8 -u -B $script @arguments
        if ($LASTEXITCODE -ne 0) { throw "GENERATOR_OR_AUDITOR_FAILED:$script" }
    } finally { Pop-Location }
}
Checkout-Pinned $source141 $pr141
Checkout-Pinned $source145 $pr145
Run-Pinned $source141 (Join-Path $source141 'scripts/editorial_rdf_combined.py') @('--output', $e141)
Run-Pinned $source145 (Join-Path $source145 'scripts/validate_c02_standards.py') @('--root', $source145, '--output', $e145)
Run-Pinned $runner (Join-Path $runner 'scripts/audit_editorial_three_graph_candidate.py') @(
    '--pr141-root', $source141, '--pr145-root', $source145,
    '--pr141-evidence', $e141, '--c02-evidence', $e145, '--out', $audit
)
$summary = Get-Content (Join-Path $audit 'summary.json') -Raw -Encoding utf8 | ConvertFrom-Json
$graph = Get-Content (Join-Path $audit 'three-graph-validation.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($summary.status -cne 'PASS_SCOPED_NOT_CANONICAL' -or
    $summary.stages.sourcePreflight -cne 'PASS' -or
    $summary.stages.idAudit -cne 'PASS_SCOPED' -or
    $summary.stages.threeGraphSHACL -cne 'PASS_SCOPED' -or
    $graph.status -cne 'PASS_SCOPED' -or @($graph.graphs).Count -ne 3 -or
    $graph.declaredReferences -ne 33 -or $graph.c02Entities -ne 53 -or
    $summary.canonicalApproval -cne 'HOLD' -or
    $summary.rightsStatus -cne 'UNKNOWN' -or
    $summary.publicationDecision -cne 'HOLD' -or
    $summary.publishable -ne $false) { throw 'THREE_GRAPH_OR_AUTHORITY_GATE_FAILED' }
Write-Host 'PASS_SCOPED_STAGEWISE_INDEPENDENT_3GRAPH'
Write-Host "Evidence directory: $root"
```

실행 전 별도 체크: `& $python -X utf8 -c 'import sys, importlib.metadata as m; assert sys.version_info[:2] == (3, 12); assert {x:m.version(x) for x in ("rdflib","pyshacl","jsonschema")} == {"rdflib":"7.1.4","pyshacl":"0.30.1","jsonschema":"4.25.1"}'` 및 `git -C $runner rev-parse HEAD`를 확인한다. 최종 감사만의 성공으로 판정하지 말고, 반드시 생성기의 `combined-validation.json`과 `result.json` 상태·종료 코드를 함께 보존한다. 실행 로그, 입력 SHA 및 아카이브는 **로컬 전용**으로 관리하고 권리 미확인 원본을 PR 첨부나 공개 아티팩트로 업로드하지 않는다.

### 실제 Windows 실행 증거와 경계

- **PS7:** PR #167 68/68 indexed Git Blob 및 보안 테스트 파일 5개 PASS, PR #169의 오프라인 계약 테스트 PASS. 각 검증은 해당 당시 HEAD에 한정된다.
- **PS8:** PR #169 HEAD `6e28877c5365e6d6c55c34d6c4cde644cfbe3e55`의 Python 3.12, 고정 엔진 및 오프라인 계약 테스트 6/6 PASS. 단일 프로세스 전체 재현은 `exit=-1`로 중단돼 **NOT_VERIFIED**.
- **PS9:** 동일 runner HEAD, PR #141 `a235fecd4ae3bdef25bc8a4300f33ba0663e8db5`, PR #145 `5818411334ca541498dbd9f950df77df3c65cad7`에서 새 RDF 생성·독립 감사 각각 exit 0. 생성기 #141 `PASS_SCOPED`, #145 `PASS_SCOPED`, 감사 `PASS_SCOPED_NOT_CANONICAL`. **PASS_SCOPED_STAGEWISE_INDEPENDENT_3GRAPH** (사용자 Windows 로그 기준, 2026-10-30).
- **PS10:** 새 N-Quads 3종의 SHA-256·출처 연결 검증 PASS, 19개 로컬 증거 파일 봉인. 비공개 ZIP SHA-256: `8edb9d1a0354a8d0f3246144cf582684d22391448924b1befb7e0d92c7774c2e`. ZIP 자체는 GitHub에 업로드하지 않았다.
- **PS11:** PR #167/#169 대표 GitHub Actions Run 4개에 포함된 Job 12개 모두 `runner_id=0`, `steps=[]`, conclusion failure. 사용자 확인에 따르면 GitHub Actions 사용 한도 초과. 원격 CI는 **HOLD**; 실행 단계가 시작되지 않았으므로 원격 테스트 실패와 혼동하지 않는다.

### 통합 승인 조건

이 재현의 `PASS_SCOPED`는 Editorial 후보 검증일 뿐이다. 독립 증거 ZIP 보존, source pin, 3-Graph SHACL 성공만으로 **Canonical Authority, Expert Review, Rights, Official Mapping, Publication, Production Deployment**를 승인하지 않는다. PR #169는 PR #150을 기반으로 하므로 선행 PR의 독립 게이트를 무시한 자동 병합을 금지한다. CI 한도 복구 전에는 추가 과금이 발생할 수 있는 Runner 재실행을 수행하지 않는다.
