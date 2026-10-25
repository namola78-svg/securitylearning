# C04 실행 회귀와 출처 7쌍 검토의 독립 통합 후보

2026-10-25 Asia/Seoul. 공통 기반은 #103
`64f909f440fe2659f18ad149f9bd56e058c648e5`다.
#105 `c99cdbf254fb2ee14e3624a376d77ba90338369f`를 단일 부모로 삼고,
#107 `0f8a4f6d96f72a797105e28b78ef7be33265c9cf`의 41개 추가 파일을 그대로 재사용한다.
기존 두 PR의 브랜치·검토표·회귀·실행 기록은 수정하지 않는다.

## 결합 이유와 고정 입력

#105는 C04 식별표 실행 회귀 15개와 workflow의 해당 검사/영수증 단계를 추가했지만
기존 전체 573개 회귀·정식 스키마는 그 작업에서 새로 실행하지 않았다.
#107은 출처 연결 62개 회귀를 포함한 635개를 새로 실행했지만 #105의 새 실행 회귀는
포함하지 않았다. 이 후보는 두 범위를 같은 입력에서 새로 검증한다.

#105의 16개 출처 검토 입력은 #107 pr103 프로필의 Git blob/SHA-256과 모두 같다.
기존 검사기·원고·snapshot·원형/새 검토표·코드를 수정하거나 핀을 갱신할 필요가 없다.
profile의 baseCommit은 그 16입력의 원래 #103 출처를 계속 뜻하며, 전체 통합 tree가
#103과 같다는 뜻으로 사용하지 않는다. 새 전체 검증의 부모·수입 HEAD는 독립 실행 기록에 남긴다.

고정 입력 대조: [`evidence/pr105-pr107-integration/followup-input-audit.json`](evidence/pr105-pr107-integration/followup-input-audit.json).

## 후속 C05/C06 콘텐츠의 별도 경계

#106 `551f78c298f7b9881f296bade27fd753f36cfc53`도 확인했다.
#107의 pr103 핀과 대조하면 14개 동일, C05/C06 module.json 두 파일만 다르다.
두 모듈 모두 technicalSources·officialSourceRecords·conceptBinding의 JSON 값은 같다.
전체 파일의 학습 사례·메타데이터 개정과 출처 기록의 보존을 구분한다.

#106의 원격 blob과 대조한 16입력 및 두 검토표만의 최소 복제에서 기존 pr103 명령은
정확히 두 경로에 REVIEW_INPUT_CHANGED/exit1을 냈다. 7쌍의 출처 행 정합성 검사는 수행돼도
프로필 전체 PASS로 승격하지 않는다. 새 핀을 만들거나 #106 원고를 이 통합에 포함하지 않는다.
이 최소 복제 결과는 #106 전체 회귀·정식 엔진·제품 실행 결과가 아니다.

## 이번 통합에서 실행할 검증

- 전체 고유 회귀: 기존 #103의 573 + #105의 15 + #107의 62 = 650개.
- 네 분할의 선택/실제 PASS 로그/완료 ID 집합을 대조한다. 이전 PR의 PASS를 합산해 새 실행으로 표시하지 않는다.
- 필수 편집 검사 5개와 정식 Draft202012 엔진 71문서를 기존 hash lock 환경에서 실행한다.
- 명시 pr103 후보는 7쌍/기존14행/로컬7참조/역사HOLD7건을 유지해야 한다.
- 원형 #98 명령과 기본 pr97은 기존 C04/검사기 두 입력의 불일치를 계속 거부해야 한다.
- #105의 실제 실행 결과를 같은 통합에서 별도 JSON 영수증으로 확보한다. 반복 실행15개를 고유650개에 중복 합산하지 않는다.

```bash
python -B -m unittest discover -s tests -p 'test_*.py' -v
python -B scripts/editorial_validation.py
python -B scripts/technical_source_reuse_profiles.py --profile pr103
python -B tests/test_c04_item_identity_integrity.py --receipt c04-integration-execution.json
```

원시 결과는 `evidence/pr105-pr107-integration/`에 보존한다.

| 이번 같은 통합 입력에서의 실제 실행 | 결과 |
| --- | --- |
| 전체 고유 Python 회귀 | **650/650 PASS, skip0** |
| 네 묶음 선택·완료 | 163/163/162/162개, 각각 exit0 |
| 필수 편집 검사 | 5/5 PASS |
| 정식 Draft202012 엔진 | 71문서 PASS, 기존6의존성 hash lock |
| 명시 pr103 출처 검토 | 7쌍/14행/7로컬 참조/역사7HOLD PASS |
| 원형 명령·기본 프로필 | 예상한 REVIEW_INPUT_CHANGED/exit1 유지 |
| C04 별도 실제 실행 영수증 | 15테스트/15행/별도1분기/추가경계30기록 PASS |
| 소스·검토 입력 전후 | 변경0 |
| 제품·브라우저·실제 인증/HTTP·운영 DB | NOT_RUN |

회귀 네 묶음 실측은 127.149/118.457/115.284/123.662초다.
실행 영수증의 반복15개와 단계·분기·경계 수는 650개 회귀 수에 추가 합산하지 않는다.
650개 선택 ID와 실제 PASS 로그의 일치·중복/누락0은 completion-verification.json에 남긴다.

이전 #107의635 PASS 및 원형38개 대조군은 당시 고정 입력의 기록이며 이번 통합의 결과로
전용하지 않는다. 이번 원형38개 대조군은 재실행하지 않는다.

## 보존·판정 한계

부모 #105의 762개 blob 및 mode/type을 모두 보존하고 #107의41개 추가 blob을 그대로 더한다.
#105 workflow의 기존 단계·신규 검사/영수증 단계·permissions·timeout도 원형 그대로다.
추가 원고·정답·배점·원천 캡처·출처 ID·의존성·검사 기준 변경은 없다.

새 C04 실행은 합성 단일 스레드 교육 구현에 대한 표/분기/경계 검증이다.
학습 효과·모든 설명의 의미·권리·원문 진위·실제 제품/HTTP/DB·동시성/내구성의 증거가 아니다.
역사 출처7건 HOLD·snapshotValidation=NOT_RUN, 원문/게시 판 동일성 UNPROVEN,
rights UNKNOWN, 공식 매핑·전문가·운영 공개 HOLD·publishable=false를 그대로 유지한다.
새 C04 실행이 과거 미캡처 출처를 소급해 검증하지 않는다.

원격 CI의 실제 checkout/설치/검사 실행은 별도다. 로컬 분할 회귀 소요를 기존 5분 job의
전체 완료 보장으로 쓰지 않는다. 원격6job NOT_RUN·출처7건 NOT_RUN·제품 NOT_RUN은 서로 다른 범위다.
CI 재실행·결제/runner/필수 검사 설정·기존 PR 수정·병합·운영 공개·배포는 수행하지 않는다.
