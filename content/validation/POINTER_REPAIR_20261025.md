# C02·C03 편집 포인터 최소 정정

2026-10-25 KST. PR #69 HEAD `7ef25b3f1413d6b8187e26ba1bb886b80b227e6f`에서 공통 검증기로 확인한 오류 12개를 정정한다. C10/C11 보강 #68은 같은 #67에서 분기한 별도 Draft이며 이번 정정에 합치거나 수정하지 않았다. #69의 최초 FAIL 결과·로그·설명은 당시의 기록으로 그대로 보존한다.

## 변경

C02·C03 각각 Q1–Q6의 자산 검토 레코드 `jsonPointer`를 `/questions/-1`에서 실제 연습문제 배열 위치로 연결했다.

| 자산 ID | 이전 | 정정 위치 |
| --- | --- | --- |
| Q1 | `/questions/-1` | `/questions/0` |
| Q2 | `/questions/-1` | `/questions/1` |
| Q3 | `/questions/-1` | `/questions/2` |
| Q4 | `/questions/-1` | `/questions/3` |
| Q5 | `/questions/-1` | `/questions/4` |
| Q6 | `/questions/-1` | `/questions/5` |

두 `module.json`을 변경 전후 재귀 비교한 결과, 위 포인터 값 12개 외 JSON 값 변화는 없다. 문자열 치환으로 파일의 나머지 바이트·순서·서식을 유지했다. 문제·정답·본문·편집 ID·학습목표·snapshot·권리·매핑·버전·개수는 보존했다.

색인 `CANDIDATE_MODULE_INDEX.json`은 두 모듈 metadata의 Git blob SHA 두 값만 갱신했다. 색인에 포함된 기존 17모듈의 파일 참조 68개는 실제 파일 바이트의 Git blob SHA와 일치한다. 부모/원천 이력과 수량·검토 상태를 새 사실로 덮어쓰지 않았다.

## 검증

```bash
python3 scripts/content_integrity.py
python3 -m unittest discover -s tests -p 'test_*.py' -v
```

| 검사 | 현재 로컬 결과 |
| --- | --- |
| 실제 편집 콘텐츠 | **PASS / exit 0**, 17모듈·700자산, 오류 0 |
| 원천/로컬 목표 차이 | 기존 정정 대장과 일치하는 9건 **REVIEW HOLD 경고** 유지 |
| 콘텐츠 회귀 | **67/67 PASS** |
| 기존 온톨로지/DTO Python | **39/39 PASS** |
| 전체 Python | **106/106 PASS** |
| 정식 JSON Schema 엔진 | **NOT_RUN** — #69의 기존 subset 검사 재사용 |
| 앱·빌드·브라우저·학습 예제·SQL·운영 DB | **NOT_RUN** |

전체 원고 정상 검사는 이제 임시 복사본에 포인터를 자동 정정하지 않고 현재 원고 그대로 통과해야 한다. 원래 12개 음수 포인터를 임시 복사본에 다시 넣는 회귀 검사를 추가했으며, 정확히 그 12개 자산에서 `ASSET_POINTER_INVALID`가 발생하는지 확인한다. 기존 일반 변조·권리 누락·승인 승격·경로/해시 검사는 그대로 실행했다.

검증기·구조 schema·고정 온톨로지 카탈로그·workflow를 바꾸거나 결함 예외를 추가하지 않았다. [현재 결과](evidence/pointer-repair/local-content-result.json), [전체 테스트 로그](evidence/pointer-repair/local-python-tests.txt), [변경·보존 영수증](evidence/pointer-repair/preservation-and-verification.json)에 입력 해시와 변경 위치를 기록했다.

## 승인·CI 경계

이 PASS는 편집 참조 정합성에 한정한다. 교육 정확성·의미 동등성·출제범위·전문가·권리·공개 승인이 아니다. **UNKNOWN/HOLD·publishable=false** 및 기존 목표 표현 검토를 유지한다.

새 제출 HEAD의 원격 CI는 PR 본문에서 run/job/runner/steps를 조회해 별도로 기록한다. 로컬 영수증은 해당 로컬 실행 당시의 상태를 나타낸다. 원격 단계가 시작되지 않으면 실제 검사는 NOT_RUN이며 로컬 PASS로 대체하지 않는다. #69의 이전 원격 실패를 이 정정본의 실행 근거로 사용하지 않는다.

main·선행 Draft 병합·배포·앱/API/운영 DB 연결·학습 evidence 쓰기는 수행하지 않았다.
