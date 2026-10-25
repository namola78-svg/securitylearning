# WSL·Ubuntu 파일 권한 검사 실행 묶음

이 묶음은 PR #115의 고정 회귀 코드와 입력을 네트워크 없이 실행한다.
회귀 commit: 95e007848d7abf583db7ca37464716c7e1530198
원래 콘텐츠 commit: 6f63abd7a9d3eb783f3e75e023a3b7549752b785
전문가/권리/공식 매핑/공개 HOLD, publishable=false 유지.

## Windows에서 실행

1. ZIP을 내려받아 압축을 푼다.
2. START-WINDOWS.cmd를 더블 클릭한다. 또는 run_wsl.py와 packet-manifest.json이 있는 폴더에서 PowerShell/터미널을 열고 아래 블록을 붙여 넣는다. Ubuntu 배포판이 여러 개면 이름순 첫 배포판을 사용한다.
3. 같은 폴더에 생긴 SecurityLearning-WSL-Result-*.zip을 대화에 첨부한다. 암호나 SSH 키는 필요 없다.

```powershell
$ErrorActionPreference = 'Stop'
$ubuntuNames = @(wsl.exe --list --quiet | ForEach-Object { $_.Replace([string][char]0, '').Trim() } | Where-Object { $_ -match '^Ubuntu' } | Sort-Object)
if ($ubuntuNames.Count -eq 0) { throw 'Installed Ubuntu distribution was not found.' }
$ubuntu = $ubuntuNames[0]
$runnerWindows = (Resolve-Path -LiteralPath '.\run_wsl.py').Path
$runnerLinux = (& wsl.exe --distribution $ubuntu --exec wslpath -a -u $runnerWindows).Trim()
if ($LASTEXITCODE -ne 0 -or -not $runnerLinux) { throw 'WSL path conversion failed.' }
& wsl.exe --distribution $ubuntu --user root --exec python3 $runnerLinux
$runExit = $LASTEXITCODE
Write-Host "Result exit code: $runExit (0=PASS, 2=PARTIAL, 1=FAIL)"
Get-ChildItem -LiteralPath . -Filter 'SecurityLearning-WSL-Result-*.zip'
```

Ubuntu에 Python3.10 이상이 필요하다. 이 묶음은 설치·업데이트·네트워크 접속·sudo·계정/그룹 생성이나 편집·mount·capability 부여를 하지 않는다. Python이나 WSL 자체를 시작하지 못하면 화면의 오류를 알려준다. 시스템 설정을 자동 변경하지 않는다.

## 실행 범위

WSL root는 합성 파일의 UID/GID/mode와 chroot 준비에만 사용한다. 부모 계정의 기존 권한은 바꾸지 않는다. 실제 T1–T6 접근은 자식 프로세스를 원래 숫자 UID/GID와 보조 그룹으로 낮추고 capability0/no_new_privs=1을 확인한 다음 실행한다. 호스트 업무 경로 /training-room은 만들지 않는다. 알려진 절대 경로는 각 자식의 새 chroot 안에서만 존재한다.

입력6개와 runner의 해시를 먼저 확인한다. 회귀 코드/패키지/본문/해설/테스트/AGENTS.md를 새 Linux /tmp 디렉터리에 복사하고, 고정26회귀와 OS CLI를 실행한다. 원본 묶음 파일의 해시가 그대로인지 확인한 뒤 임시 디렉터리를 제거한다. 같은 Windows 폴더에 새 결과 ZIP 하나만 만든다. 같은 이름의 기존 ZIP은 덮어쓰지 않는다.

UID/GID 매핑이나 파일시스템·신원 전제를 재현하지 못하면 NOT_RUN/exit2로 남는다. 지원되지 않는 환경을 성공으로 바꾸지 않는다. 각 프로세스의 시간 제한을 두며 제한 초과는 FAIL이다.

## 결과 해석

- PASS/exit0: 고정 회귀가 통과하고 정확한6사례/12개 OS 판정이 모두 PASS일 때만.
- PARTIAL/exit2: 원래 사례 중 확인하지 못한 조건이 있다. 현재 소유자 보조32판정이 일치해도 원래12판정의 성공으로 세지 않는다.
- FAIL/exit1: 모델 불일치·실행/무결성 오류. 다른 관찰이 NOT_RUN이어도 알려진 FAIL이 가려지지 않는다.

결과 ZIP은 receipt.json, os-result.json, unittest stdout/stderr, OS stderr, 입력 manifest와 파일 해시를 포함한다. 원시 결과를 받아 입력/실행 자격/12판정/정리를 대조하기 전에는 WSL 실행 성공을 확정하지 않는다. 파일 해시는 바이트 무결성 근거이며 원격 실행의 서명/증명은 아니다.

ACL·특수 비트·특권 우회·심볼릭 링크·추가 보안 정책·경합·목록 열거·생성/삭제/이름 변경/실행 및 운영 시스템 안전성 인증은 범위 밖이다.

