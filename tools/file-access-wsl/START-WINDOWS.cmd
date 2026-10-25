@echo off
setlocal
set "SL_PACKET_ROOT=%~dp0"
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; try { $names=@(wsl.exe --list --quiet | ForEach-Object { $_.Replace([string][char]0,'').Trim() } | Where-Object { $_ -match '^Ubuntu' } | Sort-Object); if ($LASTEXITCODE -ne 0 -or $names.Count -eq 0) { throw 'Installed Ubuntu distribution was not found.' }; $ubuntu=$names[0]; $runner=Join-Path $env:SL_PACKET_ROOT 'run_wsl.py'; $linux=(& wsl.exe --distribution $ubuntu --exec wslpath -a -u $runner).Trim(); if ($LASTEXITCODE -ne 0 -or -not $linux) { throw 'WSL path conversion failed.' }; & wsl.exe --distribution $ubuntu --user root --exec python3 $linux; $code=$LASTEXITCODE; Write-Host ('Result exit code: '+$code+' (0=PASS, 2=PARTIAL, 1=FAIL)'); exit $code } catch { Write-Host $_.Exception.Message; exit 1 }"
set "SL_RUN_EXIT=%ERRORLEVEL%"
pause
exit /b %SL_RUN_EXIT%
