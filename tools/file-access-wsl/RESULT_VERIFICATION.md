# 반환 ZIP의 독립 대조

2026-10-25 KST. PR #115의 WSL 실행 묶음을 실행한 뒤 돌아오는 결과 ZIP을 **실행하지 않고 읽기 전용으로** 대조한다. 기존 배포 ZIP·manifest·회귀 코드·콘텐츠·과거 근거는 바꾸지 않는다.

```sh
python3 tools/file-access-wsl/verify_result.py /path/to/SecurityLearning-WSL-Result.zip \
  --packet /path/to/SecurityLearning-WSL-Run-20261025.zip
python3 -m unittest discover -s tools/file-access-wsl -p test_verify_result.py -v
```

원본 실행 ZIP은 SHA-256 `a2e837c9c5396c8c79f2d884793652ea858992b0921a5461baa0a542fd8f0195`만 받는다. 이미 배포한 ZIP 그대로이며 새로 내려받거나 다시 실행할 필요가 없다. 결과 ZIP이 아직 없으면 실제 WSL 실행 검증은 NOT_RUN이다.

## 확인하는 것

- 압축/확장 크기·멤버 수 제한, 정확한7멤버·중복/추가 경로 거부, 압축 내부를 추출하거나 실행하지 않음.
- 결과6파일의 SHA-256 전체 커버리지, 원본 ZIP과 반환 packet manifest의 바이트 동일성. 중복 JSON key·비유한 숫자 거부.
- receipt의 고정 commit·runner·입력6개 해시, 변경 없음·임시 디렉터리 제거, 프로세스 종료/시간 제한·UNKNOWN/HOLD 경계.
- 고정 테스트 소스 AST의26개 이름과 성공 로그26개를 일대일 비교. 누락·중복·skip·상충 실패 로그·예상하지 못한 진단 출력 거부.
- 산술 결과를 고정 원본6픽스처에서 독립 계산해 비교. 원래6개 OS 사례를 각각 확인하며 보조32판정으로 대체하지 않음.
- 관찰이 있는 원래 사례의 real/effective/saved UID/GID·fsuid/fsgid·보조 그룹·capability0·no_new_privs=1, 필요한 UID/GID 매핑과 inode mode/owner/group/type·ACL/capability xattr 조건.
- 읽기·쓰기와 각 디렉터리 탐색의 실제 기록/기대값/저장된 비교/범주를 대조. 알려진 불일치 FAIL이 다른 NOT_RUN으로 가려지지 않는지 확인하며 개별12판정을 재집계.
- kernel·Python·WSL marker·상태/종료 코드의 상호 일치. 일반 Linux에서 완성된 보고서여도 WSL kernel marker가 없으면 WSL 인계 판정은 PARTIAL.

## 판정과 한계

exit0=PASS, exit2=PARTIAL, exit1=FAIL 또는 INVALID다. INVALID는 파일 구조·고정 입력·실행 전제·결과 기록에 오류/상충이 있어 그대로 채택할 수 없다는 뜻이며 교육 모델 자체의 OS 불일치를 뜻하지 않는다. FAIL은 확인 가능한 접근 불일치 또는 기록된 실행 오류다. 모든 경우 `publishable=false`, 공개 HOLD를 유지한다.

**ZIP과 해시의 일관성은 실제 실행의 인증/서명이 아니다.** 원시 관찰을 일관되게 새로 만든 위조 보고서까지 이 도구만으로 판별할 수 없다. 출력은 항상 `executionAttested=false`, `operationalCertification=false`다. WSL 표시도 kernel 문자열에 기반한 보고값으로 표시한다. 사용자 제공 실행 경위와 원시 기록을 함께 검토하며 운영 권한 안전성·공식 매핑·권리 승인을 부여하지 않는다.

## 이번 확인 범위

검사기 회귀26개는 전부 PASS였다. 원형 로컬 결과를 PARTIAL/12 NOT_RUN으로 유지했고, hash 재계산까지 한 UID/그룹/capability/inode/관찰/합계 변조, 권리 승격, skip/정리 누락, 중복 ZIP/JSON·추가 경로를 거부했다. 알려진 FAIL+다른 접근 NOT_RUN의 혼합을 FAIL/개별 합계로 보존하는 경우도 확인했다.

완성된 보고서 구조와 혼합 FAIL의 파서 경로를 시험하기 위해 **메모리 안에서만 합성 관찰**을 구성했다. 이 합성 값은 실제 OS 관찰이 아니며 결과 근거 파일로 저장하지 않는다. 테스트 통과 수·합성 수를 실제 OS 판정 수에 더하지 않는다.

`validation/result-verifier-tests.log`는 이 검사기의26개 테스트 실행이며 기존 OS 회귀26개와 별도다. `validation/verified-local-result.json`은 기존 로컬 인계 ZIP의 독립 대조 결과이고 `validation/result-verifier-manifest.json`은 코드/입력/출력 해시다. 실제 WSL 실행과 원래12판정은 여전히 NOT_RUN, 기존 제품/브라우저·전체 QA/schema는 이번에 NOT_RUN이다.
