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
- 새 실행기의 전체 고정 HEAD clone → 새 RDF 생성 → 독립 감사: **NOT_VERIFIED** (이 작성 환경의 GitHub DNS 접근 실패).
- 원격 GitHub Actions: **NOT_VERIFIED** (실제 job steps 실행 증거 없음).
- 회귀검사: 합성/오프라인 실패 경로 테스트이며 전체 RDF 재현 성공을 대체하지 않음.

이 코드는 Canonical Authority/DB/Evidence를 변경하지 않는다. 권리 상태 UNKNOWN, Canonical/공식 매핑/공개 HOLD, publishable=false가 계속 적용된다. 운영 배포나 기존 PR·main 병합은 하지 않는다.
