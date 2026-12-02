# C14·C15 추가 원고 동기화 인계

2026-10-25 / Asia/Seoul. 전문가·권리 확인·정식 온톨로지/매핑 승인·운영 공개 HOLD.

## 변경 결과

PR61에 이미 작성된 두 모듈을 이어서 개정했다. 통합 교재에 있던 자료 열람 설명·문항·카드를 재사용하며 새 독립 단원으로 중복 집계하지 않는다. PR68의 공유 자료 열람 사례 파일을 참조한다.

| 대상 | 현재 문항 / 카드 / 실습 / 목표 | 추가 | 모듈 자산 HOLD | 배점 제안 |
| --- | --- | --- | --- | --- |
| C14 소프트웨어 보안 설계 draft-2 | 11 / 7 / 2 / 4 | 설명 2블록·문항 1·카드 1 | 52 | 문항22+실습16=38 |
| C15 입력값 검증 draft-2 | 11 / 7 / 2 / 4 | 설명 2블록·문항 1·카드 1 | 61 | 문항22+실습18=40 |

기존 20문항·12카드·4실습·8목표와 기존 문항·실습·루브릭의 모든 필드는 보존했다. 원래 본문·정답·검토 인계 전체는 접두부로 보존하고 뒤에 추가 원고를 연결했다. 초기 snapshot, C15 코드·입력·실행기·영수증, C14 검증 범위는 바이트 그대로다. 이전 원고의 ‘이번 실행’·문항 수·배점은 이전 집필 단계 기록으로 읽으며 현재 배점은 추가 절과 practice.ko.json을 따른다. 합격선·자동 채점·학습자 evidence 쓰기는 없다.

## 기존 원고와 출처 고정

[통합 교재](https://chatgpt.com/library?file_id=libfile_338e64b2139c8191918a1ccc58525ba9&account_id=personal)의 version_id=13, modified_at=2026-10-24T22:30:57.904711Z, contentRevision=1.13-card-practice-concepts-draft를 전체 1–3120행으로 읽었다. 모든 청크의 버전·수정 시각이 같고 마지막 has_more=false였다. 원본은 수정하지 않았다.

C14 43개·C15 48개 선택 엔티티(고유 ID 89개)를 source.snapshot.v13.json에 별도로 고정했다. 공유 참고 2개의 반복 포장은 콘텐츠 중복 집필이 아니다. 엔티티 값·편집 ID·정렬 JSON 의미 해시·snapshot 내부 포인터와 원래 교재 포인터를 구분했다. 전체 HTML/ZIP/PDF 바이트 해시라는 주장은 하지 않는다. 기존 sourceReference는 그대로 두고 currentSourceReference를 추가했다. source.reconciliation.json은 기존 파일 해시·문항/실습 값 보존과 추가 수를 기록한다.

version 13의 별도 문항·카드·실습 개념 분류 컬렉션은 이번에 가져오지 않았다. 다른 15개 모듈의 색인 비교도 이전 version 12 기록이며 최신 재확인으로 소급 표시하지 않았다. 현재 색인은 156문항·94카드·32실습·68목표, 772개 모듈 자산 HOLD다. 공유 실습 1개·자산 11개는 별도이며 합산하지 않는다. C02/C03/C12/C13 추가 반영과 C02/C03의 기존 표현 차이 검토는 남는다.

## 통제·설계·실행의 구분

C14는 정상 입력 뒤에도 대상별 인가를 수행하는 설계와 요청 사이 철회 관찰의 한계를 다룬다. C15는 document_id 하나만 허용하는 입력 계약과 클라이언트 learner_id 추가 거절을 다룬다. 입력 검증이 인가·출력 인코딩·SQL 매개변수화와 같거나 이를 대체한다는 설명은 하지 않는다.

[OWASP 입력 검증](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)의 Introduction·Validate Structured Data·Regular Expressions와 [인가](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)의 Deny by Default·Validate the Permissions on Every Request 관련 본문을 읽었다. 제한된 기술 참고와 기존 독자 설명을 구분한다. OWASP 본문·구현 예제나 공식 출제기준·기출문제를 복제하지 않았다. 수강 상태·배정·문서 ID·응답 코드·표·문항은 기존 가상 교육 계약이다. 문헌 확인·독창성 진술은 독립 권리 승인이 아니다. 웹 관찰본이며 고정 upstream commit·원본 바이트 해시는 확보하지 않았다.

공유 자료 열람 사례는 PR68의 동일한 12파일·코드·재구성 fixture·기존 영수증을 그대로 참조한다. 그 18요청+6제약 거절은 이전의 제한된 메모리 SQLite 실행 기록이다. 이번에 재실행하지 않았으며 C14/C15에 다시 더하지 않는다. PR61의 예약/문서 함수 38회도 이번 실행 수로 채택하지 않았다. **이번에 추가한 runtime 호출은 0회**다. 실제 인증·HTTP 파서·운영 DB·저장소 직접 접근·캐시·출력 인코딩·동시 철회 원자성·제품 보안은 검증하지 않았다.

## 온톨로지·출제기준

conceptBinding·programme·mappingReferences·officialSourceRecords·authorityBoundary는 PR61/PR68의 값과 동일하다. 고정 PR31 커밋 014315756832f43234e0d24351c703edc502cb4a의 정의 draft-1·검토 binding과 여섯 연결 후보를 유지한다.

| 개념 / 연결 | 판 / 모드 | PDF 물리 위치 | 수준 |
| --- | --- | --- | --- |
| C14 / M14 | 2026 / 필기 | 9쪽 | DETAIL |
| C14 / M24 | 2027–2029 / 필기 | 8·9쪽 | DETAIL |
| C14 / M31 | 2026 / 실기 | 21쪽 | DETAIL |
| C14 / M37 | 2027–2029 / 실기 | 20쪽 | DETAIL |
| C15 / M15 | 2026 / 필기 | 9쪽 | LEAF |
| C15 / M25 | 2027–2029 / 필기 | 8쪽 | LEAF |

모두 PROPOSED/UNRESOLVED/HOLD다. ‘입력데이터 검증 및 표현’ 전체·실기 구현 환경/일정·다른 트랙 범위를 이 모듈로 충족했다고 판정하지 않는다. 공식 PDF 재취득·재해시·본문 재대조는 수행하지 않았다.

## 검증과 재현

[편집 정합성 결과](evidence/c14-c15-sync-integrity.json)와 [보존 확인 영수증](evidence/c14-c15-sync-verification.json)을 남겼다. Python 3.12.14에서 기존 문항·목표·실습·루브릭/원고 접두부/초기 파일 바이트 보존, 선택 엔티티 91기록의 값·해시·포인터, 실제 추가 본문·표, 배점·파일/앵커·113개 모듈 자산 HOLD를 확인했다.

공통 검증기를 다시 구현하지 않고 PR69 고정 HEAD 7ef25b3f1413d6b8187e26ba1bb886b80b227e6f의 Checker.module을 두 모듈에 적용했다. **2모듈·113자산, 오류0·경고0 PASS**다. 검증기/구조 제안/카탈로그/기존 subset helper의 SHA-256과 실제 입력 해시는 결과 JSON에 있다. PR69는 이 PR의 부모가 아니며 파일/워크플로를 복사·병합하지 않았다.

재현하려면 이 후보와 PR69 커밋을 별도 로컬 checkout으로 준비하고 아래 첫 경로를 PR69 checkout의 실제 경로로 바꾼다.

```python
import sys
from pathlib import Path
sys.path.insert(0, "/absolute/path/to/pr69-checkout/scripts")
from content_integrity import Checker
checker = Checker(Path.cwd())
for name in ("c14", "c15"):
    checker.module(Path.cwd() / "content/drafts/info-process-engineer" / name / "module.json")
print({"errors": checker.errors, "warnings": checker.warnings,
       "modules": checker.module_count, "assets": checker.asset_count})
raise SystemExit(1 if checker.errors else 0)
```

정식 JSON Schema 엔진은 현재 환경에 없어 NOT_RUN이며 PR69의 dependency-free subset을 사용했다. 전체 저장소 검사도 NOT_RUN이다. PR69가 기존 C02/C03에서 보고한 /questions/-1 포인터 12개를 이 PR에서 수정·예외 처리하거나 전체 콘텐츠 PASS로 덮지 않았다. 그 결함 및 제품 CI 상태는 별도 검토 대상이다. 새 제출의 원격 CI는 PR 본문에 실제 run/job 증거로 기록하며 로컬 PASS를 원격 PASS로 표시하지 않는다.

## 변경 범위와 HOLD

PR68 고정 HEAD 456c9d5f82b64acd4efae4295587be6ac04132e9 위의 별도 stacked Draft다. C14/C15의 원고·메타데이터·정정 대장·별도 snapshot, 공통 색인·README·이 인계와 두 검증 JSON만 변경한다. PR61·PR68·PR69 브랜치와 main은 수정·병합하지 않는다.

전문가 검토·자산별 저작권/허가 확인·정식 온톨로지/공식 매핑 승인·운영 공개는 HOLD, rights UNKNOWN, publishable=false다. 실제 사람 판단·권리 허가·canonical 관계·학습 evidence를 생성하지 않으며 앱/API·운영 DB·배포·결제·runner 설정도 변경하지 않는다.
