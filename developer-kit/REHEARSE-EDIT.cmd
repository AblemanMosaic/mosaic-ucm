@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "out=native-out\edit-rehearsal"
if not exist "native-journal\publish\head-preflight.input" (popd & exit /b 2)
if not exist "native-journal\receive\head-reconcile.input" (popd & exit /b 2)
if exist "%out%" (popd & exit /b 3)
call :rehearse
set "status=%errorlevel%"
if exist "%out%" > "%out%\REHEARSAL-TERMINAL.txt" echo EDIT_REHEARSAL_EXIT=%status%
if "%status%"=="0" echo Edited source held preflight and recognized the recovered head.
popd
exit /b %status%

:rehearse
call "GECK-BUILD.cmd" "fixture\mfs-head-edited.hlir" "%out%" || exit /b 5
"%out%\product.exe" < "native-journal\publish\head-preflight.input" > "%out%\preflight.bin" 2> "%out%\preflight.stderr"
if errorlevel 1 exit /b 6
"%SystemRoot%\System32\fc.exe" /b "fixture\head-unknown.result" "%out%\preflight.bin" > "%out%\preflight-compare.txt" || exit /b 7
"%out%\product.exe" < "native-journal\receive\head-reconcile.input" > "%out%\reconcile.bin" 2> "%out%\reconcile.stderr"
if errorlevel 1 exit /b 8
"%SystemRoot%\System32\fc.exe" /b "fixture\head-reconcile.result" "%out%\reconcile.bin" > "%out%\reconcile-compare.txt" || exit /b 9
exit /b 0
