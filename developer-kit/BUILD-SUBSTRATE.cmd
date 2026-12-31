@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist "native-out\MosaicCompiler.exe" (popd & exit /b 2)
if exist "native-out\substrate" (popd & exit /b 3)
mkdir "native-out\substrate" || (popd & exit /b 4)
call :build
set "status=%errorlevel%"
> "native-out\substrate\TERMINAL.txt" echo SUBSTRATE_BUILD_EXIT=%status%
popd
exit /b %status%

:build
for /f "usebackq tokens=1,2,3" %%A in ("profiles\GECK-ROSTER.txt") do (
  call :unit "%%A" "%%B" "%%C"
  if errorlevel 1 exit /b 5
)
exit /b 0

:unit
call "GECK-BUILD.cmd" "%~2" "native-out\substrate\%~1" || exit /b 1
"%SystemRoot%\System32\certutil.exe" -hashfile "native-out\substrate\%~1\product.exe" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x /c:"%~3" > "native-out\substrate\%~1\PRODUCT-SHA256.txt"
if errorlevel 1 (
  echo REFUSED: product identity differs for %~1.
  exit /b 2
)
echo Reconstructed %~1.
exit /b 0
