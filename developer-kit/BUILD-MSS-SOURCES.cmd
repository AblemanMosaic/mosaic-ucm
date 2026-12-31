@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "native-out\MosaicCompiler.exe" (popd & exit /b 2)
mkdir "native-out\mss-sources" || (popd & exit /b 3)
set "powershell=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
call :build
set "status=%errorlevel%"
> "native-out\mss-sources\TERMINAL.txt" echo MSS_SOURCE_BUILD_EXIT=%status%
popd
exit /b %status%

:build
for /f "usebackq tokens=1,2,3,4" %%A in ("profiles\MSS-SOURCE-ROSTER.txt") do (
  call :unit "%%A" "%%B" "%%C" "%%D"
  if errorlevel 1 exit /b 5
)
exit /b 0

:unit
set "out=native-out\mss-sources\%~1"
"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Source -InputSource "%~2" -SourceKind "%~4" -OutputDirectory "%out%" -Evaluator "native-out\constructor\vm-2.exe" -Compiler "native-out\MosaicCompiler.exe" || exit /b 1
"%SystemRoot%\System32\certutil.exe" -hashfile "%out%\product.exe" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x /c:"%~3" > "%out%\PRODUCT-SHA256.txt"
if errorlevel 1 (
  echo REFUSED: product identity differs for %~1.
  exit /b 2
)
echo Reconstructed %~1.
exit /b 0
