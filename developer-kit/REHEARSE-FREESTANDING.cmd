@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "freestanding-out\TERMINAL.txt" (popd & exit /b 2)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "freestanding\Rehearse-Qemu.ps1"
set "status=%errorlevel%"
popd
exit /b %status%
