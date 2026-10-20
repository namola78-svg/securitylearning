# C12 셸 스크립트 · 기술 근거 보강

확인일: 2026-10-20 (Asia/Seoul). 기준: PR #3의 `5d647589c5089d4bff01baac141f67fec9ee45a1`.

최초 보강에서는 **별도 기술 근거 B18**인 Ubuntu 배포 Bash 매뉴얼을 읽었고 GNU B10·POSIX 본문은 확보하지 못했다. 후속 대조에서 **POSIX 2024 공식 HTML 3개와 지정 절을 확보·확인**했다. GNU B10 본문은 여전히 미검증이다. 아래 최초 확인 기록과 실패 이력은 당시 상태로 보존하며, 현재 결과는 ‘POSIX 2024 본문 후속 대조’에서 구분한다.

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

## 최초 보강 당시 확보하지 못한 본문과 이력

| 대상 | 최초 보강 당시 결과 | 당시 기록 |
| --- | --- | --- |
| GNU Shell Scripts 웹 매뉴얼 | 본문 요청 timeout | B10 `SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED` |
| POSIX 2024 sh 본문 | HTTP 403 | 본문 미검증 |
| GNU What is a shell 웹 문서 | 본문 확보 실패 | 본문 미검증 |

Ubuntu 배포 매뉴얼의 확인과 GNU/POSIX 원문 미확보는 각각 다른 출처의 결과다. 이전 실패 이력을 성공으로 덮어쓰지 않았다. 기존 2차 편집 검토의 C12 의견도 당시 기록으로 보존한다.

## POSIX 2024 본문 후속 대조

후속 ID: `C12-POSIX-BODY-20261020-01`. 기준 commit: `f5f3bbeae6ddb36facbe59ff233e4c4a1bbf6b1d`, 이 보강 JSON의 당시 blob: `4a5cf9224c8d1d2b2b268473d04efefab700f8fd`. 지정 검토자 이기영의 위임에 따라 Codex AI가 작성했다(`AI_DELEGATED_BY_NAMED_REVIEWER`). 이기영의 개인 직접 심사를 기록하지 않는다.

웹 본문 도구의 POSIX 요청은 HTTP 403이었으나 **같은 공식 주소의 직접 HTTPS 요청은 HTTP 200으로 실제 HTML 바이트를 반환**했다. UTF-8 텍스트로 추출해 아래 절을 읽었고, 세 문서 머리말에서 Issue 8 / IEEE Std 1003.1-2024를 확인했다.

| 로컬 참고 ID | 공식 문서 / 읽은 절 | 응답 바이트 | SHA-256 앞 12자리 |
| --- | --- | ---: | --- |
| C12-POSIX-01 | [Definitions](https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap03.html) §3.334–3.335 | 182,262 | `0037b423cc29` |
| C12-POSIX-02 | [Shell Command Language](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/V3_chap02.html) §2.1 | 357,953 | `0889867a53fe` |
| C12-POSIX-03 | [sh](https://pubs.opengroup.org/onlinepubs/9799919799/utilities/sh.html) DESCRIPTION, OPERANDS의 command_file, INPUT FILES | 75,412 | `b6f11dc31fcc` |

전체 SHA-256·취득 시각·요청/응답 URL은 짝인 JSON의 `bodyFollowups[0].references`에 기록했다. 해시는 이번 응답 바이트 식별값이며 발행기관 체크섬·서명·장기 불변성 검증을 뜻하지 않는다. HTML 전체를 받았으나 표에 적은 절만 읽었다. 전체 규격을 검증하거나 셸 동작을 실행 시험하지 않았다.

| 관찰 | C12에 미치는 영향 |
| --- | --- |
| §3.335는 셸 명령을 담은 파일과 셸에 의한 명령 실행을 연결한다. | 파일·명령·실행이라는 핵심 설명을 뒷받침한다. |
| §2.1은 명령 언어 해석과 처리 개요를 설명한다. | 해석 주체의 근거다. 모든 확장·문법·구현의 검증은 아니다. |
| sh의 command_file 읽기에는 실행 가능 비트가 항상 필요한 것은 아니다. | 스크립트 정의에 실행 권한을 일률적 필요조건으로 추가하지 않는다. |
| INPUT FILES는 파일 유형 자체를 한정하지 않고, 셸 문법으로 해석할 앞부분의 문자·NUL 조건을 규정한다. | 기존 정의의 ‘텍스트 파일’을 모든 적합 입력 파일의 필요조건으로 해석하면 범위가 과도하게 좁다. |

편집 검토용 대안은 **“셸 명령을 담고 있으며 셸이 그 명령을 읽어 실행하는 파일.”**이다. 이 문장은 `PROPOSED_NOT_ADOPTED` 제안으로만 기록했다. 기존 C12 정의·포함/제외·별칭과 M12/M22 locator는 바꾸지 않았다. POSIX 개념 정의와 Bash 구현의 확장 범위, Q-net 두 판의 평가 깊이·동등성은 여전히 별도 판정 사항이다. 이번 후속 작업에서 Q-net 본문을 다시 읽은 것으로 표시하지 않는다.

GNU의 `/s/`와 `/software/` Shell-Scripts·index 주소 직접 요청은 HTTP 503으로 실패했다. 검색 요약의 매뉴얼 버전도 본문 검증으로 취급하지 않는다. B10은 `SEARCH_SNIPPET_ONLY_BODY_UNVERIFIED`를 유지한다. 과거 POSIX 403 실패 기록은 보존하되 현재의 지정 절 확인 결과와 구분한다.

추가 3개 참고 ID는 이 후속 기록의 로컬 ID다. 기존 핵심·개정 JSON의 기술 참고 목록과 권리 입력표에 삽입하지 않았다. 각 머리말의 IEEE·The Open Group 저작권 표시를 관찰했으나 권리자 검증·라이선스 적용 검토·재이용 승인으로 처리하지 않았다. **3개 출처별 권리와 파생 편집 내용은 각각 `UNKNOWN / HOLD`**이며 허용 행위·허락 근거는 비어 있다. 원문 HTML 전체는 Git에 넣지 않는다.

구조·보존 검사 16개가 통과했다. 원래 JSON 필드·실패 이력·정의·두 매핑 snapshot의 보존, 3개 출처 식별값, 확인 범위 제한, GNU 미검증, AI 작성자와 개인 심사 구분, 독립 권리 상태를 검사했다. 의미 승인이나 정식 매핑 검사가 아니다.

## 최초 B18의 권리와 다음 의미 판정

페이지 COPYRIGHT 절에 Free Software Foundation, Inc.와 1989–2022 연도 범위가 표시된 것을 관찰했다. 이는 권리자 검증이나 제품 재이용 허가의 확정 기록이 아니다. 허락 문서·허용 행위·지역·기간·권리 검토자·결정은 미확보다. 재이용 권한 `UNKNOWN`, 공개 `HOLD`를 유지한다. 매뉴얼 본문 전체는 저장소에 넣지 않았다.

사람 검토자는 C12의 범위와 별칭, M12/M22의 버전별 평가 범위와 관계를 개별 판정해야 한다. 이번 대조로 `SOURCE_VERIFIED`, `EXPERT_APPROVED`, `PUBLISHABLE`을 자동 부여하지 않는다.

## 변경과 검증 범위

짝인 [보강 근거 JSON](QNET_INFO_PROCESS_ENGINEER_C12_EVIDENCE_20261020.json)은 검토용 기록이다. 정식 DTO·DB 입력·학습 콘텐츠가 아니다. 기존 검토 JSON의 개념16개·연결38개·관계5개·기술 참고17개는 그대로다. 새 근거는 기준 commit/blob과 C12·M12·M22를 명시하여 참조한다.

기존 JSON에서 가져온 두 locator의 완전 일치, 참조 ID와 페이지 범위, 3개 설명의 위치, 빈 정식 ID·전문가 판정, 권리와 공개 상태를 검사했다. 기존 공식 원문과 후보·관계의 상태를 승격하지 않는다. 앱·DB·배포·학습 콘텐츠 변경과 병합은 수행하지 않는다.

## 후속 검토용 정의 판 연결

위 POSIX 본문 확인 회차에서 기록한 `PROPOSED_NOT_ADOPTED` 제안과 당시 정의 유지 기록은 보존한다. 후속 편집에서는 [별도 개정 검토 문서](QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.md)와 [개정 JSON](QNET_INFO_PROCESS_ENGINEER_REVISED_DRAFTS_20261020.json)의 `revision-3`에 C12 `draft-2`를 구체화했다. 이는 검토용 문장 반영이며 canonical 채택이 아니다. 정의 편집 당시 M12/M22는 재대조 필요로 표시했다. 후속 `official-viewer-c12-draft2-20261020-01`에서 구판 8쪽·신판 7쪽의 공식 본문 비교를 완료했으며 평가 깊이·구현 범위·판 사이 의미 관계는 미해결이다. 실제 `PROPOSED / UNRESOLVED`와 권리 `UNKNOWN / HOLD`를 유지한다. 이 보강 JSON의 원문·실패·권리 이력은 수정하지 않는다.
