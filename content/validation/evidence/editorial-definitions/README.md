# 모듈 편집 정의 ID 검사 근거

기준 Draft #91 HEAD: `c3113c951ce485c84fdca540ba4e86b749bce7ba`.

| 파일 | 실제 기록 |
| --- | --- |
| before-probes.json | 이전 구현의 임시 복사본에서 모듈 내 카드 ID 중복·모듈 간 카드 ID 재사용·본문 ID 불일치가 모두 다섯 필수 검사 PASS |
| after-probes.json | 동일 세 변조가 모두 전체 FAIL. 각 정식 엔진71문서와 입력 안정성 PASS도 별도 단언 |
| aggregate-result.json | 현재 입력에 python scripts/editorial_validation.py 실행. 필수5개 PASS·모듈 정의619·콘텐츠233/검증 기준14/관측209경로 일치 |
| full-schema-result.json | 현재 입력에 python scripts/content_schema_validation.py 실행. 기존71문서 Draft202012 엔진 및 교차 파일 검사 PASS |
| definition-inventory.json | 현재 Checker의 정의 ID 집합을 역할별 집계하고 해시 기록. 이전 #91 구현도 별도 프로세스로 읽어 실제517개 집합과 대조. 새 콘텐츠0 |
| targeted-regressions.txt | 새 정의 ID 회귀16개 실제 실행 로그 |
| full-regressions.txt | hash lock 설치 환경의 python -m unittest discover -s tests -p 'test_*.py' -v 전체 실제 로그. 종료 후 저장 |
| source-preservation.json | 원고200파일·원본 색인 JSON/Markdown·schema/catalog/lock·검토 자료 바이트 보존과 workflow jobs/permissions·제품 workflow 보존 대조 |

프로브와 새 회귀에서 모듈의 ID/참조를 변조할 때 **임시 색인 metadata blobSha도 갱신**해 오래된 색인 해시 때문에 거부하는 경우와 구분했다. snapshot·source entity 해시를 조작해 결함을 만든 것이 아니다. 실제 저장소 원고/색인은 변경하지 않았다.

619개는 본문17·목표71·블록231·문항166·모듈 실습34·카드100의 고유 정의다. 공유 실습 정의1개는 별도이며, 같은 출처의 역사/현재 캡처와 정답·해설·학습 안내/공유 참조는 새 정의가 아니다. 기존517개에서 빠졌던 카드100개·역사적 본문2개가 포함된 수이며 승인·학습 성취·새 콘텐츠 수가 아니다.

새 회귀는 두 카드 중복(모듈 내/간), 본문 선언·자산·캡처 불일치, 직접 ID를 뺀 참조의 불일치, 유효한 과거/현재 반복 참조, C02/C03 역사 형식의 무변경 확인, 캡처0개/복수에서 소유자 추정 거부, 명시된 소유자와 문맥 Lesson의 공존, 원천에 없는 선언 ID, 역사적 정의 중복과 실제 통합 실패를 다룬다. 정상 입력은 읽기 전용·네트워크/예제 실행 금지도 확인한다.

정식 JSON Schema 대상은 기존71문서로 유지한다. 이번 규칙은 교차 파일 검사이며 새로운 런타임 DTO나 승인 엔진을 만들지 않는다. 여섯 의존성의 실제 판은 JSON 결과에 있다. 원본 HTML/PDF 신규 취득, 제품·브라우저·실제 인증/HTTP/운영 DB·예제 실행은 NOT_RUN이다.

이 기록은 로컬 결과다. 원격은 PR 제출 뒤 새 HEAD의 실제 run/job/runner/steps로 별도 관찰하며 실행 단계가 없으면 NOT_RUN이다. 로컬 PASS를 원격/제품 PASS로 표시하지 않는다. 사람 판단0·UNKNOWN/HOLD·publishable=false와 기존 비원자적 입력 안정성의 한계는 유지한다.
