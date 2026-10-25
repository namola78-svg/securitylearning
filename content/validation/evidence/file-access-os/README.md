# 파일 권한 모델 — 독립 Linux 대조 회귀

## 최신 후속 검증

결과 분류의 `FAIL > NOT_RUN > PASS` 우선순위와 읽기/쓰기 개별 집계를 보강했다. 현재 회귀는 **26/26 PASS**, 원래12 OS 판정은 **0 PASS / 0 FAIL / 12 NOT_RUN**, 소유자 보조32판정은 **32 PASS / 0 FAIL / 0 NOT_RUN**다. 전체 PARTIAL/exit2 및 모든 HOLD는 유지한다. 최신 실행·입력 해시·수정 전 실패 재현은 [classification-followup/README.md](classification-followup/README.md)에 있다.

아래는 최초 HEAD `406dd803cdbbe28fc6f396fd9af94cef0f72feee`의 설계·18테스트 실행 기록이다. 기존 local-result.json / unittest.log / input-manifest.json은 과거 코드 해시의 근거로 보존하며 최신 코드의 실행 근거로 전용하지 않는다.

2026-10-25 KST. PR #113 HEAD `6f63abd7a9d3eb783f3e75e023a3b7549752b785` 위의 별도 Draft 후보. **현재 결론 PARTIAL / 정확한 T1–T6 OS 대조 NOT_RUN / 공개 HOLD**.

기존 `file-access-basics/`의 산술 QA와 과거 NOT_RUN 기록은 수정하지 않는다. 새 검사는 별도 코드·결과다. 학습 모델의 제한된 대조이며 운영 권한 안전성·자격 역량·공식 출제기준·권리 승인이 아니다.

## 입력과 실제 결과

`permissionContract`를 기존 learning-package.json에서 직접 읽는다. Git blob `681329256eb7e141fe3dde058b44948910004366`, SHA-256 `11519b74a89c34701559ea1222a66fa79b1a362bc407c97eccfeda8cf557235e`를 고정하며 변경된 패키지를 자동 승인하지 않는다. 독립 T1–T6의 적용 범주와 12개 산술 기대값을 재계산했다. 원래 본문·해설 표의 읽기/쓰기 및 본문 범주와도 대조했다.

| 사례 | 파일 범주 | 모델 읽기 | 기존 내용 쓰기 | 정확한 UID/GID의 OS 대조 |
| --- | --- | --- | --- | --- |
| T1 | 그룹(보조 그룹2300) | 허용 | 거절 | NOT_RUN |
| T2 | 그룹 | 거절 | 거절 | NOT_RUN |
| T3 | 그룹 | 허용 | 허용 | NOT_RUN |
| T4 | 그룹(기타로 재선택 금지) | 거절 | 거절 | NOT_RUN |
| T5 | 소유자(그룹/기타로 재선택 금지) | 거절 | 거절 | NOT_RUN |
| T6 | 기타 | 허용 | 거절 | NOT_RUN |

현재 Linux6.18.55 / Python3.12.14에서 uid_map/gid_map은 각각 `0 0 1`이다. 부모와 보조 검사 자식의 effective/permitted/inheritable capability는 모두0, no_new_privs=1이다. 숫자 UID1110/1111/9000, GID2200/2300/2400/9000을 매핑할 수 없다. 별도 사전 점검에서 임시 파일 chown은 EINVAL, 자식 chroot/신원 전환은 EPERM, `unshare --user --map-root-user --mount-proc true`는 uid_map 쓰기 EPERM으로 끝났다. 기존 계정·권한·매핑을 변경하거나 새 권한을 부여하지 않았다. 해당 명령은 네임스페이스 생성 가능성 사전 점검이며 회귀 프로그램의 의존성/자동 재시도가 아니다.

따라서 원래6사례/12판정의 OS PASS는 **0개**, NOT_RUN은 **12개**다. 그룹 선택·보조 그룹·기타 선택 및 원래 UID/GID 재현은 검증되지 않았다. chroot 전체 백엔드 코드는 현재 환경에서 실동작 검증되지 않았으며 지원하는 별도 폐기 가능한 Linux 환경의 실행이 남아 있다.

별도의 **현재 소유자 보조 검사16사례/32판정은 실제 open/read/write 및 chdir로 PASS**했다. 새 임시 트리에서 소유자 digit0–7과 상위 디렉터리 x 유무를 교차했다. 파일 그룹·기타에는 rw를 주어 소유자 권한 부족 시 그 자리로 보충되지 않는지 확인했다. 디렉터리 x가 있고 r/w가 없어도 알려진 경로의 기존 파일 내용 접근은 가능했고, 디렉터리 r이 있어도 x가 없으면 EACCES였다. 쓰기는 기존 파일 첫 바이트1개를 바꾸며 O_CREAT/O_TRUNC는 쓰지 않는다. 부모가 쓰기 후 바이트와 거절 시 원본 보존을 확인했다. 파일 실행 비트는 읽기/쓰기 표를 위해 포함했으며 프로그램 실행은 하지 않았다.

이 보조 검사는 숫자 UID0·capability0인 현재 소유자 관계로 재배치한 결과다. 비영 UID 가상 주체 T1–T6의 실행이나 T5 원본 실행으로 세지 않는다. `local-result.json`은 원래 픽스처와 보조 결과를 분리하고 전체 `PARTIAL`, CLI exit2를 기록한다. unittest의 보조 검사 반복 실행을 더해 OS 판정 수를 늘리지 않는다.

## 재현 범위와 격리 설계

- 각 원래 사례는 새 mkdtemp 트리로 독립 구성한다. 기존 업무 경로 `/training-room`은 호스트에 만들지 않는다. 원래 경로는 자식 chroot 안에서만 재현한다.
- 정확한 백엔드는 이미 매핑된 숫자 ID와 기존 chroot/chown/setgroups/setresgid/setresuid 능력이 있는 폐기 가능한 Linux 환경이 필요하다. passwd/group·기존 계정은 조회/편집하지 않는다. 임시 트리 안의 합성 inode만 chown/chmod한다.
- 자식은 chroot/chdir 후 모든 real/effective/saved UID/GID와 보조 그룹을 원래 actor로 설정한다. fsuid/fsgid를 조회해 확인하고 ambient capability를 비우며 effective/permitted/inheritable capability0 및 no_new_privs=1을 확인한 다음에만 syscall 대조를 수행한다. 부모 자격은 바꾸지 않는다.
- 파일/디렉터리 타입·mode/UID/GID·쓰기 가능 파일시스템·ACL/capability xattr 부재를 검사한다. 이를 확인하지 못하거나 매핑/신원/파일시스템 조건을 재현하지 못하면 NOT_RUN이다. 추가 보안 정책 전반의 부재를 인증하지 않는다.
- chdir로 각 디렉터리의 누적 경로 탐색을, O_NOFOLLOW와 기존 일반 파일의 실제 읽기/내용 쓰기로 결과를 관찰한다. EACCES만 모델 거절로 비교한다. EPERM/EROFS/ENOENT 등은 NOT_RUN이고, 확인된 모델 기대값과 반대인 EACCES/성공은 FAIL이다. 범주는 검증한 메타데이터와 자격에서 도출한 값이며 커널이 범주 이름을 직접 반환했다고 주장하지 않는다.
- 자식은10초 제한/파이프 크기 제한을 적용한다. 정해진 임시 트리 경로의 모드를 복구하고 제거한다. 회귀에서 부모 신원 보존과 임시 트리 제거도 확인했다. ACL/정책를 제거하거나 mount를 바꾸지 않는다.

ACL·특수 비트·특권 우회·심볼릭 링크·추가 보안 정책의 안전성·경합·목록 열거·생성·삭제·이름 변경·프로그램 실행·다른 파일시스템 전체는 범위 밖이다. 실제 업무 파일/운영 시스템 결과를 이 기록에 합산하지 않는다.

## 실행

표준 라이브러리만 사용한다. 저장소 루트에서:

```sh
python3 -m unittest discover -s tests -p test_file_access_os_regression.py -v
python3 scripts/file_access_os_regression.py > file-access-os-result.json
```

CLI exit0은 정확한6사례 모두 PASS일 때만, exit1은 불일치/오류, exit2는 PARTIAL/NOT_RUN이다. exit2를 성공으로 치환하지 않는다. 현재 제한 환경의 예상 결과는 exit2다. CLI를 실행하는 환경에 자동 sudo·사용자/그룹 생성·네임스페이스 재설정·새 capability 부여를 하지 않는다. 정확한 검사는 조건을 이미 갖춘 폐기 가능한 환경에서 같은 명령으로 실행하고 새 원시 결과/실행 입력 해시를 보관해야 한다.

## 검증 근거와 보존

- `local-result.json`: 산술6/12 PASS, 정확한 OS0 PASS/12 NOT_RUN, 보조16사례/32판정 PASS, 현재 환경·자식 자격·inode 메타데이터·errno·스크립트/입력 해시. 전체 PARTIAL/exit2.
- `unittest.log`: 신규 **18/18 PASS, skip0**. 12기대값 반전·소유자/그룹 재선택 오류·보조 그룹 누락·경로/특수 비트/모델 가정 변경 거부, EACCES와 EPERM/EROFS/ENOENT 구분, 미매핑 ID의 실행 차단, 자식 오류 분류, 실제 보조 검사/부모 자격/정리 확인. 합성 오류 분류 테스트는 OS 픽스처 실행으로 세지 않는다.
- `preflight.json`: 현재 ID map/capability 및 제한된 사전 점검 결과. root 숫자만으로 특권이 있다고 추정하지 않는다.
- `input-manifest.json`: 읽은 기존5파일의 원격 blob/실행 전후 SHA-256 및 신규 코드의 해시. 로컬 부분 복원 파일을 전체 checkout이라고 하지 않는다. 본문/해설의 로컬 복원 중 마지막 개행 차이를 최종 검증 전에 원격 바이트로 정정했다. 채택한18테스트 실행은 정정 후다.

기존 `file-access-basics/review_package.py` 전체 QA·정식 schema·전체 저장소 회귀·제품/브라우저·원격 CI·운영/학습자 시험은 이번 로컬 작업에서 NOT_RUN이다. 기존 QA의 과거 PASS/NOT_RUN 기록을 바꾸지 않으며 이번 결과로 전용하지 않는다. 새 원격 CI는 제출 후 실제 runner/steps로 별도 판단한다.

기존 콘텐츠·문항·정답·permissionContract의 `kernelAccessTestsRun=false`·권리 UNKNOWN·전문가/공식 매핑/공개 HOLD·publishable=false를 보존한다. 새 OS 근거는 별도 파일이며 과거 집필 시점의 필드를 소급 변경하지 않는다. canonical/학습 evidence 쓰기·앱/API/운영 DB·workflow/runner/결제/필수 검사·병합·배포 변경은 없다.
