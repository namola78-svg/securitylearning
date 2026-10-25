# TD07 검증 근거 — 2026-10-26 KST

PR #123의 고정 HEAD `2006a63a2619ac45f83af6939f87a984d869c620`에서 TD07 패키지만 추가한다. 기존 TA07·다른 다섯 패키지·원형·6패키지 색인은 수정하지 않는다. 별도 고정 base 위의 독립 Draft이며 main이나 선행 Draft를 병합하지 않는다.

[TD07 본문](../../../drafts/sw-weakness/upload-metadata/lesson.ko.md) · [출처·ID 대장](../../../drafts/sw-weakness/upload-metadata/source-scope.json) · [새 탐색 안내](../../../bridges/handbook-v47/PACKAGES_V7.ko.md) · [현재 검증](validation.json) · [새 회귀 로그](unittest.log) · [추가 확인](local-checks.json)

| 로컬 검증 범위 | 실제 결과 |
| --- | --- |
| TD07 회귀 | **23/23 PASS, skip 0**. 승인 승격 7종과 자료형/경계의 subTest는 이 23개 안에 포함 |
| 합성 메타데이터 관찰 | **16개 고유 사례 PASS**: 원본 P1~P4 기대의 재표현 4개 + 추가 12개 |
| 잘못된 검사 대조군 | bool 허용·문자열 보정·상한 제외·대문자 보정 **4종 모두 검출** |
| 신규 Draft202012 | package / practice / flashcards **3문서 PASS** |
| 구조·재사용 | 24엔티티 / 90 PROPOSED 내부 관계 / 24개 UNKNOWN-HOLD 권리 기록 / 기존 ID 8개·새 구성 ID 16개 |
| 목표 경로 | 기존 24개 경로 보존 + TD07 2개 = **26개**. TD07 각각 본문·문항·해설·카드·실습 연결 |
| 기존 TA07 회귀 | [22/22 PASS](preserved-ta07-unittest.log), [기존 검증기 PASS](preserved-ta07-validation.json). 기존 receipt를 덮어쓰지 않고 메모리 모델 재대조 |
| 기존 탐색 회귀 | [18/18 PASS](preserved-navigation-unittest.log), [기존 검증기 PASS](preserved-navigation-validation.json): 보존 schema **15문서**와 기존 24목표 경로 |
| 입력·문서 | 부모 입력 53개 SHA-256/Git blob 핀, TD07/탐색 Markdown 로컬 파일 링크 30개 PASS |

P1 `.pdf` / 정확한 정수 1048576은 허용, P2 1048577은 SIZE_RANGE 거절, P3 문자열 `"100"`과 P4 bool `true`는 SIZE_TYPE 거절이다. 새 모델은 `type(size) is int`와 포함 범위를 사용하며 자동 변환·대소문자 보정을 하지 않는다. 추가 사례에는 하한 1, 0, 음수, 실수, false, null, 대문자·겹확장자·점 없는 확장자·빈 문자열·null 확장자·정상 100이 있다. 정수 subclass 거절은 별도 단위검사의 subTest이며 16개 JSON 사례 수에 더하지 않는다.

원본 `AUTHOR_EXPECTATION_NOT_EXECUTED`·원본 단원 NOT_RUN과 [새 합성 EXECUTED receipt](../../../drafts/sw-weakness/upload-metadata/execution.receipt.json)를 분리한다. 허용·거절 모두 fileContentSafety / uploadAuthorization은 NOT_EVALUATED다. 실제 업로드·파일 바이트 파싱/내용/악성 판정·신뢰된 업로드 주체 인가·HTTP·운영 DB·저장·다운로드·학습자 수행은 **NOT_RUN / NOT_OBSERVED**다. TA07의 문서 read 인가 결과나 C15/CAP 역사적 실행을 업로드 인가·파일 안전성 증거로 쓰지 않는다. 반복 실행 수를 고유 사례 수로 늘리지 않는다.

새 독립 원고 0편, 재사용 원고 1편이다. 원형 본문 3절·문항/답안/해설 2쌍·목표 2개·개념 3개·워크시트를 보존하고 보충 본문 1절·카드 3개·워크시트 확장 실습을 추가했다. 설명 wrapper ID는 새 해설 원문 수가 아니다. 14개 교재 적용 원고와 7개 패키지를 21개 고유 원고로 합산하지 않는다.

CPython 3.12.14, 기존 `schema-engine-linux-cp312.lock`의 6개 hash-locked wheel을 로컬 캐시에서 `--no-index --only-binary=:all: --require-hashes`로 설치했다. 외부 schema 참조·retrieval을 차단한다. TD07 schema는 기존 TA07 schema 구조를 복제하고 `$id`, 캡처일 const, 카드 수 3개만 과정 단원에 맞게 조정했다. 기존 스키마·lock·검증기를 수정하지 않았다.

전체 콘텐츠 회귀·제품 TypeScript/ESLint/build·브라우저/접근성·SHACL/RDF·실제 서비스 보안 시험은 **이번 변경에서 NOT_RUN**이다. 로컬 콘텐츠 구조·합성 PASS를 전체 제품 또는 원격 CI PASS로 바꾸지 않는다. 제출 HEAD의 원격 run/job/steps는 PR 본문에 별도 기록한다.

재현:

```bash
python content/drafts/sw-weakness/upload-metadata/verify_lab.py
python scripts/sw_upload_metadata_review.py
python -m unittest discover -s tests -p 'test_sw_upload_metadata.py' -v
python -m unittest discover -s tests -p 'test_sw_object_authorization.py' -v
python -m unittest discover -s tests -p 'test_six_package_navigation.py' -v
```

officialMappings=[]·canonical ID/관계 ID=null·관계 PROPOSED·검토자/판정=null·공식 매핑/canonical 승인/전문가/권리 확인/운영 공개 HOLD·권리 UNKNOWN·publishable=false. SW 과정은 `prog:sw_weakness_diagnostician` / `program`이다. canonical/학습 evidence 쓰기 0. 배포·운영 DB·실제 계정/권한·결제/runner/필수 검사 설정 변경 없음.
