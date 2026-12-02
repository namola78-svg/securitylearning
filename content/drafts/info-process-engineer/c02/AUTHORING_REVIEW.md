# C02 집필·재사용·검토 인계

기준일: 2026-10-24 / Asia/Seoul · 작성: Codex AI

## 결과와 범위

기존 C02 원고 `editorial:20261024:requirements-review:1`를 draft-2로 이어서 정리했다. 새로운 별도 C02 단원을 중복 집필한 것으로 집계하지 않는다. 본문, 6개 서술형 문제와 각 해설, 1개 실습과 예시 답안·10점 루브릭, 4개 복습 카드를 저장소 파일로 구성했다. 3개 학습목표와 C02/정의 draft-1을 연결했다.

이 구조는 main의 별도 집필 규약 부재에 따라 제안한 편집 계층이다. 기존 canonical 데이터 모델의 콘텐츠·문제·해설·실습 구분과 개별 권리 요구를 따른다. 기존 런타임 스키마 적합성이나 앱 노출 가능성을 주장하지 않는다.

## 기존 원고·진행 작업 확인

다음 파일의 현재 본문을 읽었다. 파일의 존재와 원고 작성은 실제 배포·권리 승인·온톨로지 승인을 뜻하지 않는다.

| 확인한 자료 | 관련 범위와 처리 |
| --- | --- |
| [집필대장](https://chatgpt.com/library?file_id=libfile_cded8ad48b408191bc0daa6fbb92da1e&account_id=personal) | C04–C07 본문, 17개 후보의 집필 카드. C02의 NEW_DRAFT 표시는 뒤에 생성된 원고보다 오래된 기록이다. 이번에 대장을 수정하지 않았다. |
| [요구사항·분석모델·DB 루틴 원고](https://chatgpt.com/library?file_id=libfile_955c9f273f408191a31a2f10b9e72549&account_id=personal) | **C02 기존 본문과 검색 사례·6문항·4카드·내보내기 실습을 재사용**. C03·C08·C16은 이번 범위에서 재작성하지 않았다. |
| [보안·관계형·OSI 원고](https://chatgpt.com/library?file_id=libfile_bad40fed1b80819185b3951175ead27e&account_id=personal) | C14·C15 개정 및 C10·C13. C02 추가 중복 없음. |
| [기초 원고](https://chatgpt.com/library?file_id=libfile_d47637af23548191960966f386a5ded2&account_id=personal) | 식별·인증, 입력값 검증, 통제 목적 등. C02와 구분. |
| [접근통제 원고](https://chatgpt.com/library?file_id=libfile_0181b24596588191bb622bda0500b5b1&account_id=personal) | 역할 기반 접근통제·접근 권한 검토·직무 분리. 요구사항 검토와 합치지 않음. |
| [최소 권한 원고](https://chatgpt.com/library?file_id=libfile_47419f964d148191982de59e185981c9&account_id=personal) | 별도 보안 원칙. C02로 재분류하지 않음. |

Library 검색은 처음 복합 질의에서 결과가 없었으나, 알려진 파일을 읽고 단순 제목 검색으로 후속 원고까지 확인했다. 조회 결과가 없다는 사실을 원고 부재의 근거로 사용하지 않았다.

GitHub main `3d8985622cd61150a8f735eef23e7a58a9a49a4c`의 재귀 파일 목록에는 별도 lesson/content 집필 디렉터리가 없었다. 최근 open PR 40건(최신 #52 포함)의 제목·본문 및 콘텐츠 관련 검색을 확인한 범위에서 C02 콘텐츠 제출 PR은 찾지 못했다. 이는 모든 외부 집필 활동 부재를 보증하지 않는다.

Linear의 ‘SecurityLearning 구현·검증’ 프로젝트에서 조회된 11개 이슈에는 C02 전담 콘텐츠 이슈가 없었다. 진행 중 SEC-11·SEC-15는 각각 정책 검증과 검색 전송 진단이며 이번에 수정·완료 처리하지 않았다. 공유 필드 노트 조회는 서비스의 Tool not found 응답으로 확보하지 못했다. 담당자에게 연락하거나 새 이슈·댓글을 작성하지 않았다.

## 기존 C02에서 이어진 내용과 보강

| 항목 | 처리 |
| --- | --- |
| 모듈 신원 | 기존 editorial ID 유지, 저장소 개정 draft-2. 후보 정의는 draft-1 그대로 |
| 학습 내용 | 세 가지 검토 기준, Q-R1–Q-R3 검색 사례, 제안과 확정 구분, 개발 영향 유지 |
| 실무형 사례 보강 | Q-v1·검토 기록 ID·OPEN 상태, 가상 E1/D1/T1 조건·측정 구간의 한계 명시 |
| 실습 보강 | 기존 E-R1–E-R3를 E-v1 입력으로 고정. 빈 표와 답안, 5개 기준 × 2점 루브릭 |
| 문제 | 기존 6개 질문을 재사용하고 목표·판단 근거·부분 평가를 구조화. 신규 6문항으로 집계하지 않음 |
| 기술 출처 | 기존 N1/N2의 관련 절을 이번에 읽음. 이전 B05 기록과 다른 출처 신원으로 구분 |
| 권리 | 자산 19개별 UNKNOWN/HOLD. 작성자 진술과 실제 권리 심사를 분리 |

## 고정된 온톨로지 근거

- 부모 main: `3d8985622cd61150a8f735eef23e7a58a9a49a4c`, tree `c94734bb701dfc26c0b5c07c49ae724ff9627002`.
- [PR20](https://github.com/namola78-svg/securitylearning/pull/20): `7147d3f3e271ced2da7cb3ce891fbbf6933b8b8d`.
- [PR31](https://github.com/namola78-svg/securitylearning/pull/31): `014315756832f43234e0d24351c703edc502cb4a`.
- [revision-3 bundle](https://github.com/namola78-svg/securitylearning/blob/014315756832f43234e0d24351c703edc502cb4a/ontology/QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json): blob `39991e71476f53247f6335194806c80c72c50789`, C02 `/conceptCandidates/1`.
- [버전 인식 검토표](https://github.com/namola78-svg/securitylearning/blob/014315756832f43234e0d24351c703edc502cb4a/ontology/QNET_INFO_PROCESS_ENGINEER_VERSIONED_REVIEW_WORKSHEET_20261023.json): V3-CONCEPT-C02, V3-MAPPING-M02/M17/M28/M34의 개인 직접 검토·canonical 승인 미기록 확인.

PR20·PR31의 미병합 온톨로지 구현 전체를 가져오지 않고 고정 포인터만 참조한다. main의 fixture·스키마·후보 승인·공개 상태는 바꾸지 않는다. 후보 ID C02는 이 번들 안의 식별자이며 새로운 canonical ID가 아니다.

## 원천 확인의 수준

공식 PDF의 기간·해시·물리 페이지는 PR31의 원천 검토 기록에서 승계했다. Q-net의 991/1453 URL은 이번 직접 열기에 실패했다. 원문 PDF를 새로 취득·재해시하거나 공식 문구의 현재성을 독립 확인하지 않았다.

NASA N1 §2/§3과 N2 §4.2.1.2.3–4.2.1.2.4를 기술 참고로 읽었다. 원칙 설명 외의 사례·수치·문제·표·루브릭은 독자 집필이다. 공식 출제문장·기출문제·PDF·표준 원문·이미지는 포함하지 않는다. 제3자 표현을 복제하지 않았다는 작성 진술은 독립 저작권 심사를 대신하지 않는다.

## 다음 검토자가 확인할 사항

| 검토 | 확인할 자료와 질문 | 현재 |
| --- | --- | --- |
| 교육 정확성·난이도 | 세 기준의 설명·사례·답안의 적절성, 실습의 대안 인정 및 배점 | 전문가 미지정 / HOLD |
| 개념 경계 | C02 draft-1의 포함·제외와 본문 일치. 완성품 시험·기법 전체로 확대되지 않았는가? | HOLD |
| 판별 매핑 | M02/M17 필기의 더 넓은 범위를 분할해야 하는가? M28/M34도 전체 동일성은 미판정 | PROPOSED / UNRESOLVED / HOLD |
| 권리 | 각 자산 작성·권리 주체, 허가 근거·허용 행위·지역·기간·검토자·증거를 실제로 확인 | UNKNOWN / HOLD |
| 정식 온톨로지 | 후보 신원·정의·버전별 연결에 별도 권한자의 기록 필요 | HOLD |
| 공개·운영 | 권리·교육·매핑·대상 이용자 정책 및 서버 통합이 확인되기 전 노출 금지 | publishable=false / HOLD |

## 로컬 편집 검증

JSON 구문, 자산 19개의 개별 UNKNOWN/HOLD, 4개 매핑의 PROPOSED/UNRESOLVED와 null canonical 신원, 3개 목표 참조, 문제 6개의 답안 앵커, 실습 1개의 10점 루브릭과 전체 22점 합계, 파일 링크·본문 앵커를 실제 검사해 통과했다. 합격선·자동 채점·학습 evidence 쓰기는 없다. 신규 제품 코드를 추가하지 않았으므로 앱 빌드·브라우저·제품 회귀는 실행하지 않았다. 이 검사는 편집 구조의 정합성 확인이며 교육 정확성·권리·사람 승인·공식 매핑 검증이 아니다.

실제 사람 검토·권리 허가·공식 매핑 승인·운영 공개를 수행하지 않았다. PR 게시를 교재의 운영 공개로 해석하지 않는다.



## draft-3 원고 추가 반영 (2026-10-25)

위 기록은 이전 집필 단계로 보존했다. 최신 교재 version_id=8을 대조해 기존 문항 6개·카드 4개·실습 1개를 보존하고 목표 1개·문항 4개·카드 2개·실습 1개를 추가했다. 현재 10문항·6카드·2실습·4목표다.

source.snapshot.json은 선택 원고 엔티티의 정확한 JSON 값을, source.reconciliation.json은 기존 저장소 표현과의 차이를 기록한다. 기존 표현의 의미 동등성·목표 연결은 검토 전이며 원고 ID나 해시가 동일 문구를 뜻하지 않는다.

공유 사례 검증 계획 6개는 모두 NOT_RUN/resultEvidence=null. 원고의 실행 표기를 현재 실행 증거로 채택하지 않았다. 공식 PDF 재판독·실서비스 검증·학습 evidence 쓰기 없음. 전문가·권리·canonical·공식 매핑·공개 HOLD.


## draft-4 공유 사례 연결 — 2026-10-25

현재 11문항·7카드·2모듈 실습·4목표다. 기존 원고·배점·초기 source snapshot·표현 차이 대장은 보존했다. source.snapshot.v15.json과 source.capstone-reconciliation.json에 추가분·포인터 정정 근거를 따로 기록했다.

PR75에 포함된 PR70의 Q1~Q6 포인터 정정을 승계했고 콘텐츠·목표·권리 의미는 바꾸지 않았다. 기존 목표 차이 9건과 의미 검토는 HOLD다. 공유 CAP-EX1은 한 번만 저장하고 C03 EX3/모듈 총점으로 복제하지 않았다. 기존 24개 비교는 재실행하지 않았으며 새 runtime 0회다. 전문가·권리·정식 온톨로지/매핑·공개 HOLD.
