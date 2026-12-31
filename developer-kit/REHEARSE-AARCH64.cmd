@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "aarch64\Rehearse-Recovery.ps1"
set "status=%errorlevel%"
popd
exit /b %status%
