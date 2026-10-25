# 원문 대조 재현 명령과 입력 보호 회귀

2026-10-25 Asia/Seoul · parent PR #120 `e5fa475a9570d23829a8a752dc19d451b778f7c9`

이전 [원문 대조 기록](../followup-raw-source/README.ko.md)을 다른 작업 환경에서 같은 입력으로 재현할 수 있도록 [전용 명령](../../../../scripts/pr116_pr118_raw_source_review.py)을 추가했다. 원래 compatibility 검사기·manifest·#118 기준/검증 기록은 수정하지 않는다. 새 명령을 기존 원형 세 파일로 실제 실행해 [원문 결과](raw-result.json)와 [새 실행 영수증](receipt.json)을 별도 저장했다.

## 이번 결과

| 실행 | 결과 |
| --- | --- |
| 새 명령으로 고정 결합 view 구성 및 전체 원문 대조 | 교재235선택 값 / 과거 정의17개 / 과거 검토표17개 PASS |
| 새 입력·출력 보호 회귀 | 10/10 PASS, skip0; [실제 출력](regressions.txt) |
| 원본 세 파일·기존166검토 입력·후속 원형 집합 실행 후 재확인 | 같은 해시 유지 |
| PR #120 전용 Workflow 추가 test step | YAML/단계 정적 확인 PASS; 원격 실행은 별도 관찰 |

10개 회귀는 합성 바이트로 입력 동일성·누락·교체·중복·symlink·출력 보호와 CLI 누락 인자를 검사한다. 그10개를 실제 교재/정의 원본 검증10회로 표시하지 않는다. 실제 원문 대조는 위 별도 실행이다. 기존124/76/98/8회귀·11문서·32변형을 다시 수행하거나 이번 테스트 수와 합산하지 않았다.

## 재현

검증한 환경은 Linux / CPython3.12다. Windows 자체에서 검증한 결과가 아니며 WSL Ubuntu에서 같은 방식으로 실행할 수 있다. Git checkout은 원형 바이트가 유지돼야 한다. CRLF 자동 변환 등으로 입력 해시가 바뀌면 실패하며, 이를 새 해시로 자동 고정하지 않는다.

아래 명령은 저장소 루트에서 실행한다. 원본 세 파일의 ID/해시는 [앞선 영수증](../followup-raw-source/receipt.json)에 고정돼 있다. 교재 원본은 version47 / 10,827,948바이트이며 과거 두 JSON은 기록된 원래 Git blob이다. 현재 경로의 다른 판으로 대체하면 실패한다.

```bash
python -m unittest discover -s tests -p 'test_pr116_pr118_raw_source_review.py' -v
python scripts/pr116_pr118_raw_source_review.py \
  --output ../raw-source-review-new-run \
  --handbook /path/to/version47.html \
  --catalog-drafts /path/to/catalog-drafts.json \
  --catalog-worksheet /path/to/catalog-worksheet.json
```

`--root`로 checkout을 명시할 수도 있다. `--output`은 checkout 밖의 아직 존재하지 않는 폴더여야 한다. 기존 결과 폴더를 재사용하거나 원본을 가리키는 symlink를 제공하면 실패한다. 세 인자는 모두 필수다. 누락을 NOT_PROVIDED/PASS로 조용히 통과시키지 않는다. 이 명령은 원본을 내려받거나 과거 결과를 덮어쓰지 않는다.

입력은 원형 source-values/ontology-catalog의 SHA-256/Git blob SHA와 먼저 대조한다. 고정166파일을 별도 임시 디렉터리에 복사하고 고정 #116 후속22파일을 겹친 뒤 원형 source-chain CLI에 세 원본을 제공한다. 실행 후 고정 입력과 세 원본 해시를 다시 확인한다. HTML/JavaScript·교육용 SQL/셸 예제를 실행하지 않고 JSON 텍스트만 읽는다.

## Workflow 및 검토 경계

변경한 workflow는 이번 PR #120에서 새로 만든 `pr116-pr118-compatibility.yml`뿐이다. 그 파일에 합성 입력 보호10회귀 단계를 추가했다. 원래 #118의 Workflow 6개·권한·timeout·wheel lock·필수 검사 설정은 그대로다. 세 원문이 CI에 제공된 것으로 가장하지 않으며, 새 test step은 실제235/17/17 원문 대조를 실행하지 않는다.

원격 job의 실행 증거는 PR 본문에서 새 HEAD별로 관찰한다. 로컬 source-only replay의 PASS와 원격 NOT_RUN/VALIDATION_HOLD는 구별한다. 이 명령은 전체5패키지607관계·정식11문서·제품/E2E·전체 콘텐츠 회귀·SHACL/RDF를 새로 재검증한 결과를 내지 않는다. 새 원문 실행으로 기존 의미/공식 기준·권리를 승인하지 않는다.

canonical/학습 evidence 쓰기0·semanticApprovals0·rightsStatus=UNKNOWN·expertApproval/publicationDecision=HOLD·publishable=false. main/선행 Draft 병합·운영 DB 반영·콘텐츠 공개·수동 CI 재실행·runner/결제 설정 변경은 없다.
