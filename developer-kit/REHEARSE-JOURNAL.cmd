@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "SEMCRYS_REVISION="
pushd "%~dp0" || exit /b 1
if not exist "native-out\BUILD-TERMINAL.txt" (
  echo REFUSED: build the carried source first.
  popd
  exit /b 2
)
if exist "native-journal" (
  echo REFUSED: native-journal already exists. Use a fresh extraction.
  popd
  exit /b 3
)
mkdir "native-journal" || (popd & exit /b 4)
call :rehearse
set "status=%errorlevel%"
> "native-journal\TERMINAL.txt" echo JOURNAL_EXIT=%status%
if "%status%"=="0" echo Published and restored the R065 pair and verified the restored witness signature.
popd
exit /b %status%

:rehearse
"%SystemRoot%\System32\findstr.exe" /x /c:"BUILD_EXIT=0" "native-out\BUILD-TERMINAL.txt" >nul || exit /b 5
call :hash "fixture\trusted-issuer.key" a022e662e9d1a6d99d53f1cd4aa0a20425210ab0c0ef2815683ae202e63f7afd || exit /b 48
call :hash "fixture\trusted-executor.key" b4ed5201693e6217221d3b894526a11a9290285e1aed33fa303b434c86f76f62 || exit /b 49
call :hash "fixture\signed-revocation.bin" 0e25299e27b0e625733037ef4282eeee3caf6b83919a8c6a9d3ba2133a2596f0 || exit /b 50
call :hash "fixture\signed-permit.bin" 6e8b6594e3abe5483a70188cc3db7a76d41da4dbd8ccafdb58265436f8023042 || exit /b 51
call :hash "fixture\signed-dispatch.bin" d0cb7156fe4da31fa3113daeae95fe665e03dc6bcf0b500ff62a7e0db84a154c || exit /b 52
call :signed "fixture\trusted-issuer.key" "fixture\signed-revocation.bin" "native-journal\revocation" || exit /b 53
call :signed "fixture\trusted-issuer.key" "fixture\signed-permit.bin" "native-journal\permit" || exit /b 54
call :signed "fixture\trusted-executor.key" "fixture\signed-dispatch.bin" "native-journal\dispatch" || exit /b 55
mkdir "native-journal\publish\source" || exit /b 10
mkdir "native-journal\receive" || exit /b 11
"native-out\R065Append.exe" < "fixture\terminal.request" > "native-journal\publish\source\journal.frame" 2> "native-journal\append.stderr"
if errorlevel 1 exit /b 12
"%SystemRoot%\System32\fc.exe" /b "fixture\terminal.frame" "native-journal\publish\source\journal.frame" > "native-journal\append-compare.txt" || exit /b 13
"native-out\R065Reader.exe" < "native-journal\publish\source\journal.frame" > "native-journal\before.summary" 2> "native-journal\inspect.stderr"
if errorlevel 1 exit /b 14
"%SystemRoot%\System32\fc.exe" /b "fixture\terminal.summary" "native-journal\before.summary" > "native-journal\inspect-compare.txt" || exit /b 15
copy /b "fixture\witness.bin" "native-journal\publish\source\witness.bin" >nul || exit /b 44
call :witness "native-journal\publish\source" "native-journal\before-witness" || exit /b 45
"native-out\MosaicStateProbe.exe" < "fixture\initial-state.bin" > "native-journal\publish\source\state.bin" 2> "native-journal\probe.stderr"
if errorlevel 1 exit /b 16
"%SystemRoot%\System32\fc.exe" /b "fixture\final-state.bin" "native-journal\publish\source\state.bin" > "native-journal\probe-compare.txt" || exit /b 17
copy /b "fixture\mfs-expected.bin" "native-journal\publish\mfs-expected.bin" >nul || exit /b 18

pushd "native-journal\publish" || exit /b 19
call :publish
set "step=%errorlevel%"
popd
if not "%step%"=="0" exit /b %step%

copy /b "native-journal\publish\mfs-0000000000000001.crys" "native-journal\receive\mfs-0000000000000001.crys" >nul || exit /b 30
copy /b "native-journal\publish\expected-index.sha256" "native-journal\receive\expected-index.sha256" >nul || exit /b 31
copy /b "fixture\mfs-expected.bin" "native-journal\receive\mfs-expected.bin" >nul || exit /b 32
pushd "native-journal\receive" || exit /b 33
call :receive
set "step=%errorlevel%"
popd
if not "%step%"=="0" exit /b %step%

"native-out\R065Reader.exe" < "native-journal\receive\restored\source\journal.frame" > "native-journal\after.summary" 2> "native-journal\restore-inspect.stderr"
if errorlevel 1 exit /b 40
"%SystemRoot%\System32\fc.exe" /b "native-journal\before.summary" "native-journal\after.summary" > "native-journal\restore-summary-compare.txt" || exit /b 41
"%SystemRoot%\System32\fc.exe" /b "fixture\terminal.frame" "native-journal\receive\restored\source\journal.frame" > "native-journal\restore-journal-compare.txt" || exit /b 42
"%SystemRoot%\System32\fc.exe" /b "fixture\final-state.bin" "native-journal\receive\restored\source\state.bin" > "native-journal\restore-state-compare.txt" || exit /b 43
call :witness "native-journal\receive\restored\source" "native-journal\after-witness" || exit /b 46
"%SystemRoot%\System32\fc.exe" /b "fixture\witness.bin" "native-journal\receive\restored\source\witness.bin" > "native-journal\restore-witness-compare.txt" || exit /b 47
copy /b "native-journal\receive\restored\source\journal.frame"+"fixture\terminal.event" "native-journal\duplicate-terminal.request" >nul || exit /b 56
"native-out\R065Append.exe" < "native-journal\duplicate-terminal.request" > "native-journal\duplicate-terminal.stdout" 2> "native-journal\duplicate-terminal.stderr"
set "duplicate_exit=%errorlevel%"
> "native-journal\DUPLICATE-TERMINAL.txt" echo DUPLICATE_TERMINAL_EXIT=%duplicate_exit%
if not "%duplicate_exit%"=="29" exit /b 57
for %%F in ("native-journal\duplicate-terminal.stdout") do if not "%%~zF"=="0" exit /b 58
exit /b 0

:witness
copy /b "%~1\journal.frame"+"%~1\witness.bin" "%~2.frame" >nul || exit /b 1
"native-out\R072Witness.exe" < "%~2.frame" > "%~2.roots" 2> "%~2.stderr"
if errorlevel 1 exit /b 2
"%SystemRoot%\System32\fc.exe" /b "fixture\witness.roots" "%~2.roots" > "%~2.compare.txt" || exit /b 3
call :signed "fixture\trusted-executor.key" "%~1\witness.bin" "%~2" || exit /b 4
exit /b 0

:signed
copy /b "%~1"+"%~2" "%~3.signed-frame" >nul || exit /b 1
"native-out\SignatureFrame.exe" < "%~3.signed-frame" > "%~3.signature-input" 2> "%~3.project.stderr"
if errorlevel 1 exit /b 2
"native-out\MosaicEd25519.exe" < "%~3.signature-input" > "%~3.signature-result" 2> "%~3.verify.stderr"
if errorlevel 1 exit /b 3
"%SystemRoot%\System32\fc.exe" /b "fixture\signature.pass" "%~3.signature-result" > "%~3.verify-compare.txt" || exit /b 4
exit /b 0

:hash
"%SystemRoot%\System32\certutil.exe" -hashfile "%~1" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x /c:"%~2" >nul
exit /b %errorlevel%

:publish
"..\..\native-out\SemCrys.exe" --crys > "compose.stdout" 2> "compose.stderr"
if errorlevel 1 exit /b 20
copy /b "output.crys" "input.crys" >nul || exit /b 21
"..\..\native-out\CrysIndexPin.exe" < "input.crys" > "expected-index.sha256" 2> "index.stderr"
if errorlevel 1 exit /b 22
for %%F in ("expected-index.sha256") do if not "%%~zF"=="32" exit /b 23
copy /b "..\..\fixture\head-absence.prefix"+"expected-index.sha256"+"..\..\fixture\head-zero.root" "head-preflight.input" >nul || exit /b 59
"..\..\native-out\MfsHeadDecision.exe" < "head-preflight.input" > "head-preflight.result" 2> "head-preflight.stderr"
if errorlevel 1 exit /b 60
"%SystemRoot%\System32\fc.exe" /b "..\..\fixture\head-absence.result" "head-preflight.result" > "head-preflight-compare.txt" || exit /b 61
"..\..\native-out\MfsPublish.exe" --mfs-publish > "publish.stdout" 2> "publish.stderr"
if errorlevel 1 exit /b 24
exit /b 0

:receive
"..\..\native-out\MfsPublish.exe" --mfs-reconcile > "reconcile.stdout" 2> "reconcile.stderr"
if errorlevel 1 exit /b 34
"..\..\native-out\CrysIndexPin.exe" < "mfs-0000000000000001.crys" > "observed-index.sha256" 2> "observed-index.stderr"
if errorlevel 1 exit /b 62
copy /b "..\..\fixture\head-reconcile.prefix"+"expected-index.sha256"+"observed-index.sha256" "head-reconcile.input" >nul || exit /b 63
"..\..\native-out\MfsHeadDecision.exe" < "head-reconcile.input" > "head-reconcile.result" 2> "head-reconcile.stderr"
if errorlevel 1 exit /b 64
"%SystemRoot%\System32\fc.exe" /b "..\..\fixture\head-reconcile.result" "head-reconcile.result" > "head-reconcile-compare.txt" || exit /b 65
copy /b "mfs-0000000000000001.crys" "input.crys" >nul || exit /b 35
"..\..\native-out\SemCrys.exe" --uncrys > "restore.stdout" 2> "restore.stderr"
if errorlevel 1 exit /b 36
exit /b 0
