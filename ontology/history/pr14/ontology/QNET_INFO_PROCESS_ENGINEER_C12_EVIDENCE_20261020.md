# C12 셸 스크립트 · 기술 근거 보강

확인일: 2026-10-20 (Asia/Seoul). 기준: PR #3의 `5d647589c5089d4bff01baac141f67fec9ee45a1`.

C12 핵심 정의를 본문에서 비교할 **별도 기술 근거 B18**을 확보했다. Ubuntu 공식 배포 사이트의 Bash 매뉴얼에서 셸 명령 파일과 그 실행에 관한 설명을 읽었다. GNU 웹 매뉴얼 B10과 POSIX 본문은 이번에도 확보하지 못해 미검증 기록을 유지한다.

이 보강은 AI 보조 출처 대조이며 사람 전문가의 의미 판정이 아니다. 개념과 매핑은 `PROPOSED`, 관계는 `UNRESOLVED`, 재이용 권한은 `UNKNOWN`, 공개는 `HOLD`다.

## 출처와 확인 위치

| 항목 | 관찰값 |
| --- | --- |
| 문서 | [Ubuntu Noble bash(1): GNU Bourne-Again SHell](https://manpages.ubuntu.com/manpages/noble/man1/bash.1.html) |
| 출처 성격 | Ubuntu가 공식 배포하는 Bash 매뉴얼 |
| 페이지 표시 패키지 | bash `5.2.21-2ubuntu4` |
| 배포판 계열 | Ubuntu 24.04 LTS (noble) |
| 확인한 절 | DESCRIPTION, ARGUMENTS, COMMAND EXECUTION |
| 확인 수준 | `BODY_EXCERPT_READ` — 관련 본문 절의 텍스트 확인 |
| 파일 신원 한계 | 독립 다운로드 파일의 SHA-256·발행기관 서명·웹 페이지 불변성은 미확인 |

B18은 이 보강 문서의 로컬 참고 ID다. 기존 검토 JSON의 17개 기술 참고 항목에 삽입하지 않았다. 페이지에 표시된 패키지 버전은 출처 식별 정보이며 Q-net 지정 버전이나 채택할 소프트웨어 버전을 뜻하지 않는다.

## 정의와의 대조

기준 C12 정의: **셸이 해석하는 명령을 텍스트 파일에 기록하여 실행할 수 있게 한 프로그램.**

| 대조 ID | 본문 위치 | 확인한 설명의 요약 | 정의와 연결되는 부분 |
| --- | --- | --- | --- |
| SC01 | DESCRIPTION | 파일이나 표준 입력에서 읽은 명령을 Bash가 실행한다. | 해석 주체와 파일 입력 |
| SC02 | ARGUMENTS | 조건에 맞는 파일 인자를 명령 파일로 읽고 실행한다. | 셸 명령을 담은 파일의 실행 |
| SC03 | COMMAND EXECUTION | 셸 명령을 포함하는 파일을 셸 스크립트로 부르는 문맥이 있다. | 파일과 shell script 용어의 연결 |

세 요약은 문헌의 관련 문맥을 편집자가 정리한 것이다. C12의 파일·명령·실행이라는 핵심 설명에 본문 근거가 생겼다. 모든 셸의 문법·실행 규칙, POSIX 전체 사양이나 일반 개념의 최종 경계까지 검증한 것은 아니다. Bash 구현에 관한 설명을 다른 셸의 공통 사양으로 확대하지 않는다.

기존 C12 정의·포함/제외 범위·별칭은 수정하거나 채택하지 않았다. JSON의 `CORE_DESCRIPTION_SUPPORTED_BY_IMPLEMENTATION_MANPAGE`는 이 보강 결과의 설명값이며 lifecycle 상태가 아니다.

## Q-net 연결 후보에 미치는 영향

| 기존 후보 | 판 / PDF 위치 | 기존 원문 위치 | 보강 후 상태 |
| --- | --- | --- | --- |
| M12 | 2026 / p.8 | 프로그래밍언어활용 > 3. 응용 SW 기초 기술활용 > 1. 운영체제 기초 활용 > 5. shell script | `PROPOSED / UNRESOLVED` |
| M22 | 2027~2029 / p.7 | 프로그래밍 언어 활용 > 3. 응용 SW 기초 기술활용 > 1. 운영체제 기초 활용 > 5. 쉘 스크립트 | `PROPOSED / UNRESOLVED` |

위 위치는 기준 검토 JSON의 locator를 그대로 참조했다. 이번에 Q-net PDF를 새로 확보하거나 그 바이트를 다시 대조한 결과로 표시하지 않는다. 원문 적용기간·파일 해시·검증 기록은 [공식 원천 레지스트리](official-source-registry.md)와 [원문 대조 기록](QNET_INFO_PROCESS_ENGINEER_REVIEW_20261020.md)을 따른다.

B18은 Q-net 출제기준이나 개정 설명이 아니다. 구판 영문과 신판 한글 표현의 평가 범위·동등성·별칭 채택은 여전히 미판정이다. 편집 명칭 ‘셸’로 원문의 ‘쉘’을 덮어쓰지 않는다. 정식 Concept/ExamItem ID와 전문가 판정은 비어 있다.

## 확보하지 못한 본문과 이력

| 대상 | 이번 결과 | 유지할 상태 |
| --- | --- | --- |
| GNU Shell Scripts 웹 매뉴얼 | 본문 요청 timeout | B10 `SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED` |
| POSIX 2024 sh 본문 | HTTP 403 | 본문 미검증 |
| GNU What is a shell 웹 문서 | 본문 확보 실패 | 본문 미검증 |

Ubuntu 배포 매뉴얼의 확인과 GNU/POSIX 원문 미확보는 각각 다른 출처의 결과다. 이전 실패 이력을 성공으로 덮어쓰지 않았다. 기존 2차 편집 검토의 C12 의견도 당시 기록으로 보존한다.

## 권리와 다음 의미 판정

페이지 COPYRIGHT 절에 Free Software Foundation, Inc.와 1989–2022 연도 범위가 표시된 것을 관찰했다. 이는 권리자 검증이나 제품 재이용 허가의 확정 기록이 아니다. 허락 문서·허용 행위·지역·기간·권리 검토자·결정은 미확보다. 재이용 권한 `UNKNOWN`, 공개 `HOLD`를 유지한다. 매뉴얼 본문 전체는 저장소에 넣지 않았다.

사람 검토자는 C12의 범위와 별칭, M12/M22의 버전별 평가 범위와 관계를 개별 판정해야 한다. 이번 대조로 `SOURCE_VERIFIED`, `EXPERT_APPROVED`, `PUBLISHABLE`을 자동 부여하지 않는다.

## 변경과 검증 범위

짝인 [보강 근거 JSON](QNET_INFO_PROCESS_ENGINEER_C12_EVIDENCE_20261020.json)은 검토용 기록이다. 정식 DTO·DB 입력·학습 콘텐츠가 아니다. 기존 검토 JSON의 개념16개·연결38개·관계5개·기술 참고17개는 그대로다. 새 근거는 기준 commit/blob과 C12·M12·M22를 명시하여 참조한다.

기존 JSON에서 가져온 두 locator의 완전 일치, 참조 ID와 페이지 범위, 3개 설명의 위치, 빈 정식 ID·전문가 판정, 권리와 공개 상태를 검사했다. 기존 공식 원문과 후보·관계의 상태를 승격하지 않는다. 앱·DB·배포·학습 콘텐츠 변경과 병합은 수행하지 않는다.
