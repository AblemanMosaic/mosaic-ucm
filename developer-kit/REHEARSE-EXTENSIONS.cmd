@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "output=native-out\extension-rehearsal"
set "products=native-out\mss-sources"
set "fixture=fixture\extensions"
set "powershell=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
mkdir "%output%" || (popd & exit /b 2)
call :rehearse
set "status=%errorlevel%"
> "%output%\TERMINAL.txt" echo EXTENSION_REHEARSAL_EXIT=%status%
popd
exit /b %status%

:rehearse
for /f "usebackq tokens=1,2" %%A in ("%fixture%\CASES.txt") do (
  call :decision "%%A" "%%B"
  if errorlevel 1 exit /b 3
)
for %%M in (adoption base build curation ui) do (
  call :wasm "%%M"
  if errorlevel 1 exit /b 4
)
call :polyglot || exit /b 5
call :json || exit /b 6
exit /b 0

:decision
"%products%\%~2\product.exe" < "%fixture%\%~1.input" > "%output%\%~1.result" 2> "%output%\%~1.stderr"
if errorlevel 1 exit /b 1
call :same "%fixture%\%~1.expected" "%output%\%~1.result" "%~1"
exit /b %errorlevel%

:wasm
"%products%\wasm-native-wasm-assembler\product.exe" < "%fixture%\wasm\%~1.plan" > "%output%\%~1.wasm" 2> "%output%\%~1.wasm.stderr"
if errorlevel 1 exit /b 1
call :same "%fixture%\wasm\%~1.wasm" "%output%\%~1.wasm" "%~1.wasm"
exit /b %errorlevel%

:polyglot
"%products%\polyglot-frontend\product.exe" < "%fixture%\polyglot.input" > "%output%\polyglot.frame" 2> "%output%\polyglot.stderr"
if errorlevel 1 exit /b 1
"%powershell%" -NoProfile -File "tools\Extract-Polyglot-Hlir.ps1" "%output%\polyglot.frame" "%output%\polyglot.hlir" || exit /b 2
"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Source -InputSource "%output%\polyglot.hlir" -OutputDirectory "%output%\polyglot" -Evaluator "native-out\constructor\vm-2.exe" -Compiler "native-out\MosaicCompiler.exe" || exit /b 3
"%output%\polyglot\product.exe" < "%fixture%\polyglot-args.input" > "%output%\polyglot.result" 2> "%output%\polyglot-execute.stderr"
if errorlevel 1 exit /b 4
call :same "%fixture%\polyglot.expected" "%output%\polyglot.result" polyglot
exit /b %errorlevel%

:json
for %%J in (duplicate overflow trailing) do (
  call :refusal "%%J"
  if errorlevel 1 exit /b 1
)
exit /b 0

:refusal
"native-out\constructor\owner-json.exe" < "%fixture%\json-%~1.input" > "%output%\json-%~1.result" 2> "%output%\json-%~1.stderr"
set "terminal=%errorlevel%"
> "%output%\json-%~1.exit" echo IMPORT_EXIT=%terminal%
if not "%terminal%"=="29" exit /b 1
for %%F in ("%output%\json-%~1.result") do if not "%%~zF"=="0" exit /b 1
exit /b 0

:same
"%SystemRoot%\System32\fc.exe" /b "%~1" "%~2" > "%output%\%~3.compare"
exit /b %errorlevel%
