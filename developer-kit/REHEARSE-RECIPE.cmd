@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "out=native-out\law-edit"
set "vm=native-out\constructor\vm-2.exe"
set "reference=native-out\constructor\MoCom-R025-Win64.exe"
if exist "%out%" (popd & exit /b 2)
call :rehearse
set "status=%errorlevel%"
if exist "%out%" > "%out%\REHEARSAL.txt" echo RECIPE_REHEARSAL_EXIT=%status%
if "%status%"=="0" echo Changed grammar law regenerated a compiler that accepts the added whitespace byte.
popd
exit /b %status%

:rehearse
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "Construct-Native.ps1" -Mode Owner -OutputDirectory "native-out\law-edit-owner" -Architecture "fixture\law-edit\compiler-architecture-v10.json" || exit /b 9
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "Construct-Native.ps1" -Mode Compiler -OutputDirectory "%out%" -Evaluator "%vm%" -Compiler "native-out\MosaicCompiler.exe" -DeckDirectory "native-out\law-edit-owner" || exit /b 3
"%reference%" < "fixture\law-edit\clean.hlir" > "%out%\reference.elf" 2> "%out%\reference.stderr"
if errorlevel 1 exit /b 4
"%reference%" < "fixture\law-edit\vertical-tab.hlir" > "%out%\original.refused" 2> "%out%\original.stderr"
set "old=%errorlevel%"
> "%out%\ORIGINAL-EXIT.txt" echo ORIGINAL_EXIT=%old%
if "%old%"=="0" exit /b 5
for %%A in ("%out%\original.refused") do if not "%%~zA"=="0" exit /b 6
"%out%\product.exe" < "fixture\law-edit\vertical-tab.hlir" > "%out%\accepted.elf" 2> "%out%\edited.stderr"
if errorlevel 1 exit /b 7
"%SystemRoot%\System32\fc.exe" /b "%out%\reference.elf" "%out%\accepted.elf" > "%out%\COMPARISON.txt"
if errorlevel 1 exit /b 8
exit /b 0
