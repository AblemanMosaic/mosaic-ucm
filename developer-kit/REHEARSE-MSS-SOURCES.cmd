@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "native-out\mss-sources\TERMINAL.txt" (popd & exit /b 2)
set "out=native-out\mss-source-rehearsal"
set "products=native-out\mss-sources"
set "fixture=fixture\mss-sources"
mkdir "%out%" || (popd & exit /b 3)
call :rehearse
set "status=%errorlevel%"
> "%out%\TERMINAL.txt" echo MSS_SOURCE_REHEARSAL_EXIT=%status%
popd
exit /b %status%

:rehearse
for /f "usebackq tokens=1,2" %%A in ("%fixture%\CASES.txt") do (
  call :case "%%A" "%%B"
  if errorlevel 1 exit /b 4
)

"%products%\semcrys-token-pack\product.exe" < "%fixture%\semcrys\pack.request" > "%out%\packed.crys" 2> "%out%\pack.stderr"
if errorlevel 1 exit /b 5
call :same "%fixture%\semcrys\expected.crys" "%out%\packed.crys" pack || exit /b 6
copy /b "%fixture%\semcrys\verify.prefix"+"%out%\packed.crys" "%out%\verify.request" >nul || exit /b 7
copy /b "%fixture%\semcrys\restore.prefix"+"%out%\packed.crys" "%out%\restore.request" >nul || exit /b 8
"%products%\semcrys-token-verify\product.exe" < "%out%\verify.request" > "%out%\verified.digest" 2> "%out%\verify.stderr"
if errorlevel 1 exit /b 9
call :same "%fixture%\semcrys\expected.digest" "%out%\verified.digest" verify || exit /b 10
"%products%\semcrys-token-restore\product.exe" < "%out%\restore.request" > "%out%\restored.txt" 2> "%out%\restore.stderr"
if errorlevel 1 exit /b 11
call :same "%fixture%\semcrys\expected.txt" "%out%\restored.txt" restore || exit /b 12
echo Matched SemCrys SPV2 pack, verify and restore.
exit /b 0

:case
"%products%\%~2\product.exe" < "%fixture%\%~1.input" > "%out%\%~1.result" 2> "%out%\%~1.stderr"
if errorlevel 1 exit /b 1
call :same "%fixture%\%~1.expected" "%out%\%~1.result" "%~1" || exit /b 2
echo Matched %~1.
exit /b 0

:same
"%SystemRoot%\System32\fc.exe" /b "%~1" "%~2" > "%out%\%~3.compare"
exit /b %errorlevel%
