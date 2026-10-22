# C01·C12 신규 기록의 독립 검증

검사일: 2026-10-22 (Asia/Seoul). 작성자: Codex AI. 사람의 직접 전문가 심사·승인이 아니다.

PR #7 `903bf7620eb871425855b190a9ff5ccd4d643820` 위의 독립 후속 변경이다. 원본 PR #3과 기존 PR #7 브랜치를 수정하지 않는다. PR #3의 움직이는 최신 브랜치를 자동 추적하지 않으며, 아래 고정 기록만 검사한다.

## 실제 입력과 신원

- 신규 입력 commit: `55bcbeb9c6c790c9059344828e9d11d50d6020a6`.
- 신규 기록이 참조한 기준 commit: `c56250b7d45c949d9a0194cbc68cb834a7f13c5f`.
- 두 commit의 실제 tree를 대조했다. 변경은 C01 JSON/Markdown 추가, C12 구조화 JSON 추가, 개정 Markdown 수정의 네 경로다. 핵심·개정·입력표·C11·C12 근거 JSON은 동일하다.
- 새 gate는 현재 commit의 실제 파일 10개와 기준 commit의 개정 Markdown 1개를 읽는다. 경로별 Git blob SHA는 별도 계약과 결과 JSON에 모두 기록한다. 문서 안에 적힌 SHA를 검증 없이 신뢰하는 방식이 아니다.

| 대상 | 확인 Git blob SHA |
| --- | --- |
| C01 보강 JSON | `e6b66a16858dd6a937e2faffe5da970b3d6e3b0f` |
| C01 보강 Markdown | `4bcb8e1ef6cd63a387646c7ce4e50fbbadd68ccd` |
| C12 구조화 JSON | `e530a93b2fe19c96741dd41cd394f263307d17ef` |
| 현재 개정 JSON | `39991e71476f53247f6335194806c80c72c50789` |
| 현재 개정 Markdown | `9b5a8c98378bf754ad09ee0a736a88c6275bcb1f` |
| 기준 개정 Markdown | `a957097bdd5a34662a5dfd828ac77f2bcf29a5ab` |

## C01 결과

실제 C01 정의 snapshot과 M01/M27/M33 전체 snapshot을 개정 JSON에 대조했다. 원문 locator·적용기간·과거 PDF 해시·이전 위임 판단·빈 canonical/전문가 필드가 일치한다.

NASA 로컬 참조 두 개와 별도 권리 두 개, 기술 주장 다섯 개와 여섯 영역의 연결을 확인한다. B15는 기존 전역 참조의 재확인이며 새 전역 출처가 아니다. 기능·성능·OS·네트워크·DBMS 다섯 영역은 `PARTIAL_CONTEXT_ONLY`, 비즈니스 융합 분석은 `UNVERIFIED_IN_READ_SCOPE`다. SRS 지침과 현행 상태 분석을 동일시하지 않는다. 원문 주소·표시 버전·읽은 절·응답 크기·해시·취득 이력은 보강 기록의 범위 안에서 보존한다.

SRS의 두 응답은 같은 크기이지만 다른 해시다. 이를 같은 바이트·문헌 개정·발행기관 보증으로 해석하지 않는다. 이번 검사기는 NASA 본문을 취득하거나 기존 열람 사실을 독립 재현하지 않았다.

C01은 `PROPOSED / DEFERRED_FOR_MORE_EVIDENCE`, 세 매핑은 `PROPOSED / UNRESOLVED`, 출처·파생 내용은 `UNKNOWN / HOLD`다. 전역 기술 참고 18개와 기준 권리 20개에 로컬 보강을 합치지 않는다.

## C12 결과

현재 개념 snapshot, M12/M22의 locator·기간·역사적 PDF 해시, POSIX 로컬 참조 세 개의 URL·응답 크기·기록된 해시·판·읽은 절을 실제 기준 기록과 대조했다. 기준 Markdown의 독립 경계 절은 현재 Markdown에 보존된다. 여섯 경계의 관찰과 편집 해석은 Markdown 표의 실제 셀과 JSON을 대조한다.

시간상 다른 세 기록을 구분한다.

1. draft-1의 `OVERLAPPING_SCOPE` 위임 권고는 그 정의 판의 이력이다.
2. draft-2 정의 편집 당시의 `NOT_REASSESSED_FOR_DRAFT_2`는 당시 snapshot이다.
3. 과거 공식 뷰어 대조 후 `UNRESOLVED_FOR_DRAFT_2_AFTER_BODY_COMPARISON`이 현재 권고다. 본문 대조 완료는 의미 해결·매핑 승인과 다르다.

기준 Markdown에는 앞선 POSIX 지정 절의 재수신·재확인 기록이 있다. 새 JSON은 그 기록을 구조화한 것으로, 이번 구조화 단계의 새 Q-net/POSIX/Bash 원문 취득·PDF 재해시를 주장하지 않는다. B18의 과거 본문 관찰, 후속 503, GNU B10 본문·버전 미검증을 각각 보존한다. 빈 파일·주석 전용 입력, 공식 평가 깊이·판 사이 의미 관계·별칭은 미해결이다.

C12는 draft-2/PROPOSED, 실제 매핑 두 개는 `PROPOSED / UNRESOLVED`, 권리·파생 내용은 `UNKNOWN / HOLD`다.

## 검사 구현과 실행 결과

새 검사기: `scripts/qnet_c01_c12_record_validation.py`. 고정 계약: `ontology/qnet-c01-c12-record-boundaries-v1.json`. 별도 fixture는 실제 확보 기록의 값과 Markdown을 보존하며, 실행 중 후보에서 예상 지문을 재생성하지 않는다. 계약 수정은 별도 검토 대상이다.

실제 파일의 blob 검증, 기존 C11/C12 gate 재사용, snapshot·출처·이력·Markdown 교차 대조를 수행한다. 새 기록의 모든 필드와 자유서술을 고정해 기존 boolean이 false인 채 승인 주장이 추가되거나 알 수 없는 권한 필드가 삽입되는 경우도 거부한다. 이는 고정 기록 계약이며 임의 문장의 의미를 판정하는 일반 언어 검증기는 아니다.

로컬 Python 3.12.14에서 다음을 별도로 실행했다.

| 구분 | 결과 |
| --- | --- |
| 기존 PR #7 테스트 | 291/291 PASS; 기존 테스트 파일·검사기 불변 |
| 신규 실패 회귀 | 36/36 PASS; `tests_new_records`에서 별도 실행 |
| 실제 신규 입력 gate | PASS; 현재 10개 blob + 기준 Markdown blob 일치 |

36은 여러 변조 시나리오를 포함한 테스트 메서드 수다. 과거 자료에 적힌 C01 26개·C12 구조화 36개 자체 검사 수와 별개이며 합산하지 않는다. 327은 기존/합성/회귀를 포함한 두 suite 합계이고, 새 원문의 의미를 327번 검증했다는 뜻이 아니다.

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s tests_new_records -v
python scripts/qnet_c01_c12_record_validation.py /path/to/pr3-55bcbeb /path/to/pr3-c56250b --report /path/to/result.json
```

GitHub Actions는 Python 3.11/3.13의 각 job에서 기존 291개와 신규 36개를 분리 실행한다. 기존 c56250b 고정 입력 gate를 유지하고 55bcbeb의 새 기록 gate를 추가한다. 원본 PR #3의 코드는 실행하지 않는다. 신규 결과 JSON은 로그와 job summary에 별도 표시한다. 이 문서의 로컬 실행 결과를 원격 CI 완료로 표시하지 않는다. 실제 CI 결과와 실행 링크는 후속 PR 설명에서 별도로 기록한다.

## 승인과 의미 한계

`wholeRevisionValidated=false`, `sourcesReacquired=false`, `sourceBodiesIndependentlyVerified=false`다. 새 자료에서 검사 계약 위반을 발견하지 않았지만, 전체 개념의 정확성·원문 열람 사실·사람 신원·발행기관 보증·재이용 허가를 독립 검증한 결과가 아니다.

AI 위임 판단과 이기영의 개인 직접 심사는 별개다. 개인 직접 승인·canonical 승인·공식 매핑 생성·승격·재이용 허가 생성은 0이다. 원본 JSON·승인 상태·학습 콘텐츠·앱·DTO·DB·운영 데이터·배포 설정은 변경하지 않는다. 병합·학습 콘텐츠 공개·운영 변경은 수행하지 않는다.
