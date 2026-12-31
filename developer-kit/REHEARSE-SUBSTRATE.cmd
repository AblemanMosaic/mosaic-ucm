@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "native-out\substrate\TERMINAL.txt" (popd & exit /b 2)
set "out=native-out\substrate-rehearsal"
if exist "%out%" (popd & exit /b 3)
mkdir "%out%" || (popd & exit /b 4)
call :rehearse
set "status=%errorlevel%"
> "%out%\TERMINAL.txt" echo SUBSTRATE_REHEARSAL_EXIT=%status%
popd
exit /b %status%

:rehearse
for /f "usebackq tokens=1,2" %%A in ("fixture\substrate\CASES.txt") do (
  call :case "%%A" "%%B"
  if errorlevel 1 exit /b 5
)
exit /b 0

:case
"native-out\substrate\%~2\product.exe" < "fixture\substrate\%~1.input" > "%out%\%~1.result" 2> "%out%\%~1.stderr"
if errorlevel 1 exit /b 1
"%SystemRoot%\System32\fc.exe" /b "fixture\substrate\%~1.expected" "%out%\%~1.result" > "%out%\%~1.compare"
if errorlevel 1 exit /b 2
echo Matched %~1.
exit /b 0
