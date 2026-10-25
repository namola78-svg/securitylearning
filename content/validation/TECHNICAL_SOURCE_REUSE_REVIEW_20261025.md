# 기술 출처 7쌍의 편집 참고 연결 후보

2026-10-25 Asia/Seoul. 기준은 Draft PR #97의 고정 HEAD
`42ab9212a98aa315b3a24494c505946eabad9dc4`다. 최초 개별 대조는 #94의
`7b096df3d19ee7e0842b830b59966fe5f968f594`에서 수행했다.
C02–C07 모듈 6개와 snapshot 6개의 Git blob이 두 HEAD에서 모두 같음을 확인했다.

## 재사용할 자료와 변경 범위

- 검토용 연결표: `review/technical-source-reuse-candidates-20261025.json`.
- 읽기 전용 대조: `scripts/technical_source_reuse_review.py`.
- 신규 회귀: `tests/test_technical_source_reuse_review.py`.
- 이 안내를 포함해 새 파일 4개뿐이다. 기존 모듈·snapshot·검사기·스키마·색인·workflow를 변경하지 않는다.

연결표는 C02 N1/N2, C03 N3, C04–C07 T-NIST-1–4 각각의 기존 행과 같은 모듈의
SYNC 행을 가리킨다. 기존 행의 JSON 포인터·의미 해시·검사 날짜·열람 상태와
SYNC 행의 JSON 포인터·의미 해시, 기존 snapshot의 파일·ID·엔티티 해시·두 포인터·
Library 판/수정 시각을 고정한다. 16개 의존 입력의 Git blob/SHA-256도 기록한다.

| 항목 | 확인할 수 있는 범위 | 입증하지 못한 범위 |
| --- | --- | --- |
| NASA 3쌍 | 같은 URL·출처 코드와 대응 편집 참고 기록 | 과거와 현재 원문 본문·게시 판 동일성 |
| NIST 4쌍 | 위 항목과 기존 편집 ID·원본 교재 포인터의 일치 | 정의·주석 원문 전문·게시 개정일·과거 본문 해시 |
| 엔티티 SHA-256 | 저장된 TechnicalReference JSON 값과 SYNC 참조의 일치 | NASA/NIST 원문 HTML·HTTP 응답 바이트 |
| Library version 8/9 | snapshot의 편집 교재 판과 참조 메타데이터의 결속 | NASA/NIST 출판 문서의 판 |

통합 교재의 `/entities/485` 같은 포인터와 압축 snapshot의 `/entities/35` 같은
실제 위치를 구분한다. 원래 교재 인덱스로 압축 snapshot을 조회하지 않는다.
NIST 네 쌍의 ID 일치도 역사 기록의 자동 대체나 별칭 선언을 뜻하지 않는다.

7개 캡처 엔티티는 출처명·URL·원래 참고 기록·과거 열람 주장이다. 모두
`SOURCE_AUTHORING_RECORD_READ_NOT_FRESH_WEB_VERIFICATION`을 기록한다.
새 연결표는 SYNC의 열람 주장을 새로운 원문 검증으로 채택하지 않는다.
원문 재취득이나 snapshot 복제본을 추가하지 않는다.

## 검증 명령과 판정

저장소 루트에서 실행한다. 새로운 의존성 설치는 없다.

```bash
python -B scripts/technical_source_reuse_review.py
python -B -m unittest discover -s tests -p test_technical_source_reuse_review.py -v
```

검증기는 기존 `strict_json`, JSON pointer, `semantic_hash`, `Checker.structure`,
`Checker.unique`, `Checker.technical_source/source_ref`, 기존 미캡처 지문 7건을 재사용한다.
새 원문·권리·전문가 판단 엔진을 만들지 않는다. 새 연결표의 상태 필드는 제안 상태로만
허용하며, 이는 승인 규칙을 새로 정의하는 것이 아니다. 네트워크·예제·제품을 실행하거나
후보를 모듈에 적용하는 경로가 없다. 결과는 stdout에만 내보낸다. 정상은 exit 0,
결함/입력 부재는 exit 1이며, 실패 결과도 HOLD·publishable=false로 남긴다.

정상 범위는 **7쌍·기존 출처 14행·SYNC 로컬 참조 7행·역사 HOLD 7행**이다.
모듈 6개·snapshot 6개의 구조 검사는 기존 부분 스키마 검사이며 정식 Draft 2020-12
엔진 검증을 대신하지 않는다. 기존 정식 71문서나 5개 필수 편집 게이트를 새로 통과했다고
주장하지 않는다. #97의 출처 관계 검사와 원격 CI 설정에 자동 편입하지 않는다.

회귀는 후보 누락/중복/다른 짝, 승인/원문 동일성 승격, 역사 BODY_READ 재표기,
입력 해시를 다시 맞춘 출처 삭제·중복·역사 기록 변경·snapshot 변조,
잘못된 포인터/판/수정 시각, 경로 이탈·같은 바이트 symlink, 중복 JSON 키,
입력/연결표 읽기 중 변경, CLI 성공/실패와 읽기 전용·네트워크 미사용을 확인한다.

## 그대로 남는 HOLD와 한계

모든 후보는 `PROPOSED_NOT_APPLIED`, `recordReplacementAllowed=false`다.
기존 미캡처 7행의 `snapshotValidation=NOT_RUN`, rights UNKNOWN,
공식 매핑 미승인, 전문가 검토 HOLD, 운영 공개 HOLD, publishable=false를 유지한다.
확인하지 못한 원문/문서 판 동일성은 `UNPROVEN`이다.

연결표의 설명 문장에 대한 의미 판단은 자동화하지 않는다. PASS는 고정 입력 사이의
편집 추적 정합성일 뿐이다. 검사 코드와 기준표를 함께 고치는 경우를 독립 서명으로
차단하지 않으며, 전후 읽기 지문은 원자적 snapshot·파일 잠금이나 관측되지 않은 ABA
변경 검출을 보장하지 않는다. 원문 동일성 판단이 필요한 후속 작업에서는 기존에 보존된
원문·게시 개정 정보·문장별 근거부터 확인해야 한다.

후보 7건을 기술 출처 7건으로 새로 더하거나 기존 93행/86로컬/7미캡처 집계를 바꾸지 않는다.
새 ID·canonical/학습 evidence·승인 기록·DB 쓰기·공개·배포·병합을 수행하지 않는다.
