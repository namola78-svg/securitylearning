# 공통 편집 검증과 검토 대장의 필수 네 검사

후속 [입력 안정성 검사](INPUT_STABILITY_20261025.md)까지 필수다. 아래 네 내용 검사에 더해 inputStability가 PASS해야 전체 PASS이며, 검사 도중 입력/검증기 변경이나 실제 읽기 범위 누락도 실패한다. 원자적 파일시스템 snapshot이나 독립 서명을 제공하는 것은 아니다.

고정 기반은 #88 HEAD `f5241323ee88cb2a4227d84b110c05e64e16e24f`, 추가 검토 대장은 #87 HEAD `cd23800ab7aad129ede3ce554c93e2938abdea6d`다. #88은 C02/C03 안내·정식71문서·270회귀, #87은 C14/C15 분류·네 실습의 과거 근거·211회귀를 각각 검증했다. 두 회귀 수를 단순 합산하지 않는다. #87 고유 대장 회귀30개를 #88에 연결하고 통합 실행기 회귀를 추가한다.

기존 common Checker/정식 엔진/안내 검사/목표 대장/security_annotation_review.py를 재사용한다. 새 콘텐츠 스키마 엔진이나 분류·권리 판단 알고리즘을 다시 만들지 않는다. 단일 부모의 별도 검토 브랜치이며 main·기존 PR을 병합/수정하지 않는다.

## 한 명령과 네 독립 결과

기존6의존성 hash lock을 설치한 CPython3.12/Linux x86_64 환경에서 실행한다. 통합 명령은 의존성을 설치하거나 네트워크·학습 예제를 실행하지 않는다.

```bash
python scripts/editorial_validation.py
python scripts/editorial_validation.py --root /path/to/isolated-copy
```

| 필수 검사 | 재사용 함수/코드 | 범위 |
| --- | --- | --- |
| editorial | content_integrity.validate_repository | 모듈/공유/안내의 ID·파일/앵커·출처·해시·목표·온톨로지 판·권리 정합성 |
| fullSchema | content_schema_validation.validate_full | 실제 Draft202012 엔진71문서와 교차 파일 검사 |
| objectiveReview | editorial_review_handoff.check_packet | C02/C03 기존 목표 차이9건과 결정적 JSON/Markdown·입력 해시 |
| securityReview | security_annotation_review.check | C14/C15 선택107원형/동일89엔티티·네 실습의 과거 근거/비중복 대장 |

모두 required=true이며 네 결과가 모두 PASS일 때만 전체 편집 검사 PASS다. 어떤 단계가 실패해도 나머지 검사를 시도하고 개별 상태를 남긴다. 정상 exit0, 결함/변조/예상 밖 검사 오류 exit1, 필수 정식 엔진 부재로 NOT_RUN이 있으면 exit2다. 엔진 부재를 stdlib 통과로 대체하지 않는다. 다른 원격/제품/교육 효과·공개 gate까지 통과했다는 뜻도 아니다.

통합 출력은 단계별 수·오류 코드/종류를 요약한다. 세부 근거는 기존 개별 명령으로 확인할 수 있다.

```bash
python3 scripts/content_integrity.py
python scripts/content_schema_validation.py
python3 scripts/editorial_review_handoff.py --check
python3 scripts/security_annotation_review.py --check
```

스키마/원고가 정상이어도 검토 JSON에 승인 값을 넣거나 Markdown만 바꾸면 해당 필수 대장이 FAIL하고 전체도 FAIL한다. 선택 원천을 삭제했을 때도 대장을 조용히 제외하지 않는다. `--root`는 두 대장에도 같은 대상 루트를 전달하므로 원래 작업 디렉터리의 정상 대장을 대신 검사하지 않는다.

## CI 연결과 범위

기존 editorial/stdlib job은 원래 회귀/원고/목표 대장 검사에 C14/C15 회귀30개와 대장 확인을 추가한다. full-schema job은 기존 전체 회귀·정식 문서 검사 뒤 통합 명령을 실행한다. 개별 JSON과 통합 결과는 각각 artifact로 보존한다. 기존 두 job·timeout·6의존성 lock·제품 workflow·runner/필수 검사/결제 설정은 바꾸지 않는다.

정식71문서는 module17/practice17/snapshot29/공유4/안내4다. 검토 대장2종과 선택 원천107개를 정식 런타임 DTO 문서로 추가하지 않는다. 안내 원형202개·C14/C15 원형107개는 서로 다른 고정 원천의 편집 선택 값이며 신규 문항/실습·성취 수가 아니다.

과거 코드5개 해시·예약16회/공유 documentFlow22회=고유38호출을 기존 검사로 읽고 대조한다. C14/EX1은 설계 판단/후속 계획이며 그 실습의 함수 실행 근거로 승격하지 않는다. C14/EX2와 C15/EX2는 같은 과거 기록으로 중복 집계하지 않는다. 공유 CAP의18요청/6제약 거절은 별개이며 이번 실행이 아니다.

원고200파일·편집 ID·snapshot·문제/답안·배점·온톨로지/공식 판·권리 및 실습 영수증을 #88과 동일하게 보존한다. #87의 소스/원형/JSON 대장을 재사용하며 Markdown의 고정67문서 설명만 현재 선언된 안내도 검사한다는 문장으로 바꾼다. 기존 개별 evidence의67/171/191/201/211 결과는 당시 이력으로 보존하고 새 전체 결과는 별도 디렉터리에 저장한다.

## HOLD 유지

C02/C03 목표 차이9건, C14/C15 원천 실행 표기2건, C02/C03 안내의 미취득 개념 힌트1건·대상 밖 연결8회·과거 활동 맥락3개는 각각 다른 보류 범위다. 합격/공개 승인이 아니며 모두 사람 판단/근거를 기다린다. 두 대장의 사람 판정은0, 매핑은 PROPOSED/UNRESOLVED, 권리는 UNKNOWN, 공개 HOLD·publishable=false다.

정식 엔진 로컬 PASS는 원격 PASS가 아니다. 새 PR의 run/job/runner/steps를 제출 후 별도로 확인하고 단계가 없으면 NOT_RUN으로 기록한다. 외부 원본/공식 PDF 신규 취득·전문가/권리 승인·앱/API/운영 DB 연결·학습 evidence/canonical 쓰기·학습 예제/브라우저/제품 실행·공개/배포는 하지 않는다.
