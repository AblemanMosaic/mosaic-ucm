@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if exist "arm-storage-out" (popd & exit /b 2)
if not exist "native-out\BUILD-TERMINAL.txt" (
  call "BUILD-NATIVE.cmd"
  if errorlevel 1 (popd & exit /b 3)
)
"%SystemRoot%\System32\findstr.exe" /x /c:"BUILD_EXIT=0" "native-out\BUILD-TERMINAL.txt" >nul || (popd & exit /b 4)
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "arm-storage\Build-ArmStorage.ps1"
set "status=%errorlevel%"
popd
exit /b %status%
