# 목표 연결 차이 검토 인계

C02 4건과 C03 5건의 기존 `PRESERVED_OBJECTIVE_VARIANT_REVIEW_HOLD` 경고를 사람 검토에 넘기기 위한 읽기 전용 파생 자료다. 의미 동등성·교육 적합성·전문가 승인·권리 승인을 판정하지 않는다. 원고·편집 ID·기존 대조 기록은 유지한다.

- [사람이 읽는 대장](OBJECTIVE_VARIANT_REVIEW_20261025.md)
- [기계 비교용 JSON](objective-variants.json)

각 행에는 저장소 문항/정답/해설/루브릭, 고정 출처의 문항/정답/해설, 양쪽 목표와 목표 문구, 출처 snapshot/pointer/엔티티 해시, 정의 개정과 미승인 매핑 맥락이 있다. 저장소 `modelAnswer`/`rationale`과 출처 `answer`/`explanation`의 필드명 대응을 명시한다. 문자열 차이는 의미 차이의 판정이 아니다.

`baselineContentHead`는 최초 대장을 만든 #78 HEAD의 고정 표지이며 현재 Git HEAD라고 주장하지 않는다. 최신성은 실제 입력 파일 12개의 SHA-256과 매번 재생성한 전체 내용의 일치로 검사한다. 공유 콘텐츠를 포함한 공통 편집 정합성 검사가 먼저 통과해야 생성/확인이 가능하다.

```bash
python3 scripts/editorial_review_handoff.py --check
python3 -m unittest discover -s tests -p 'test_editorial_review_handoff.py' -v
```

생성 명령은 stdout에만 출력한다. 검사 명령은 입력과 대장을 수정하지 않는다. JSON 중복 키, 항목 누락/중복, 해시·원고·목표·루브릭 변경, Markdown만 변경한 경우도 실패한다. 목표 연결을 바꿔 경고 행이 사라져도 기존 대장과 불일치하므로 실패한다.

원고를 정당하게 수정하면 대장을 다시 생성하고 변경 근거와 함께 검토해야 한다. `--check` 실패를 없애려고 임의로 원고나 대장을 수정하거나, 재생성을 사람 검토 완료로 간주해서는 안 된다. 향후 실제 사람 판단은 별도로 권한과 근거가 확인된 검토 기록을 통해 다뤄야 한다. 현재 생성기는 사람 판정 필드를 모두 `null`로 유지하고 승인 값의 주입을 거부한다.

9건 모두 `REVIEW_HOLD`, 권리 `UNKNOWN`, 공개 `HOLD`, `canonicalApproval=null`, `publishable=false`다. 앱/API/운영 DB 연결, 예제 실행, 신규 외부 출처 수집, 전문가/권리 승인 및 공개는 수행하지 않는다. 로컬 검사 결과는 원격 CI 실행 결과와 별도로 기록한다.
