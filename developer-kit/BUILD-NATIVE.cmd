@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if exist "native-out" (
  echo REFUSED: native-out already exists. Use a fresh extraction.
  popd
  exit /b 2
)
mkdir "native-out" || (popd & exit /b 3)
call :build
set "status=%errorlevel%"
> "native-out\BUILD-TERMINAL.txt" echo BUILD_EXIT=%status%
if "%status%"=="0" echo Native compiler, MSS sources, journal tools and apps built.
popd
exit /b %status%

:build
call :hash "bootstrap\MosaicCompiler.exe" 5b760bd1e4c6b07352c6a15867fc8b2e06ab1994e0a87571b71459febb6ab423 || exit /b 10
call "constructor\BUILD-CONSTRUCTOR.cmd" || exit /b 11
call :construct "native-out\MosaicCompiler.exe" "source\toolchain\mosaic-mcct-frontend-v4.hlir" "native-out\MCCTFrontend.exe" 6adcd4a764939b8d0597c32d2ce3198e0d3dd18cbea3b46692cd6404a66457cd || exit /b 34
call :construct "native-out\MosaicCompiler.exe" "source\toolchain\mosaic-mcct-linker-v5.hlir" "native-out\MCCTLinker.exe" 3d401c38dc11229243953e17130df698647d3d030b68ed6e8082e4d729a65edd || exit /b 34
call :construct "native-out\MosaicCompiler.exe" "source\toolchain\mosaic-native-receipt-v5.hlir" "native-out\NativeReceipt.exe" 84206d9816510c66fc3534772702439a7efe46698c0696cf5a6150cfe75e5ae7 || exit /b 34
call :construct "native-out\MosaicCompiler.exe" "source\toolchain\mosaic-sha256-v3.hlir" "native-out\NativeSha256.exe" 7efe90c283d9ba60cda3f3df6d1d8c478d83ac24d912b36ef86d5a83149bb5ff || exit /b 34
call :construct "native-out\MosaicCompiler.exe" "constructor\owner-json.hlir" "native-out\OwnerJsonSelfRebuilt.exe" 0555cdd63b08ad6a76233623bc2c8f1f025e715561177fc7698191224baeb540 || exit /b 38
call "BUILD-SUBSTRATE.cmd" || exit /b 35
call :construct "native-out\MosaicCompiler.exe" "source\win64-app-compiler.hlir" "native-out\Mosaic-Win64-App-Compiler.exe" 1aeb1703edc684b7d8596d0eaf59c127d4738f54f34a27a40067c8e8ac4f6a1a || exit /b 12
copy /b "native-out\substrate\state-probe\product.exe" "native-out\MosaicStateProbe.exe" >nul || exit /b 36
call :construct "native-out\MosaicCompiler.exe" "source\r065-reader-win64.hlir" "native-out\R065Reader.exe" e286b1df1cececa478c33dc625829a0a56de942c17b01f19428afc43c17ab892 || exit /b 14
call :construct "native-out\MosaicCompiler.exe" "source\r065-append-win64.hlir" "native-out\R065Append.exe" 08be6b4811c0bc54aef3220880c933c12a0b3b2452b82ae6840146f4fa1f9d64 || exit /b 15
call :construct "native-out\MosaicCompiler.exe" "source\r072-witness.hlir" "native-out\R072Witness.exe" f015d2f353415e62a9f4ffcb70991b067a391af65aff590b592aa99cdf8989ff || exit /b 31
call :construct "native-out\MosaicCompiler.exe" "source\mosaic-ed25519.hlir" "native-out\MosaicEd25519.exe" 9ce51cdd12e39cadfed7ee5f32be297b0f667e6f6051bf8647113494d7efb2d8 || exit /b 32
copy /b "native-out\substrate\signature-frame\product.exe" "native-out\SignatureFrame.exe" >nul || exit /b 36
copy /b "native-out\substrate\crys-index-pin\product.exe" "native-out\CrysIndexPin.exe" >nul || exit /b 36
call :construct "native-out\Mosaic-Win64-App-Compiler.exe" "source\semcrys-built.hlir" "native-out\SemCrys.raw" d5e51d5fac9463dc03efd268331ecc2ec0c3b5df4d1c26fdc161e4f9b3178b0f || exit /b 17
copy /b "native-out\substrate\semcrys-resources\product.exe" "native-out\SemCrysResources.exe" >nul || exit /b 36
call :hash "calculator-assets\glyph-masks.bin" d7fcee3ab33fa18ca18f4e6360a8085cef1b4bf00e5ce98812af4fe57b475179 || exit /b 25
call :hash "calculator-assets\mosaic-rainbow-sun.ico" 75daf1543a11ad5d054a05904c962e528898a5ea5f544ca9d7520e8d3448e665 || exit /b 26
copy /b "native-out\SemCrys.raw"+"calculator-assets\mosaic-rainbow-sun.ico"+"calculator-assets\glyph-masks.bin" "native-out\SemCrys.resource-frame" >nul || exit /b 27
"native-out\SemCrysResources.exe" < "native-out\SemCrys.resource-frame" > "native-out\SemCrys.exe.partial" 2> "native-out\SemCrys.exe.stderr.txt"
if errorlevel 1 exit /b 28
call :hash "native-out\SemCrys.exe.partial" 08b9caa5e94315819472ffed8696626cc72d532082c4c6451fe87c150d08bdce || exit /b 29
move /y "native-out\SemCrys.exe.partial" "native-out\SemCrys.exe" >nul || exit /b 30
echo Built native-out\SemCrys.exe
call :construct "native-out\Mosaic-Win64-App-Compiler.exe" "source\mfs-publish-built.hlir" "native-out\MfsPublish.exe" 7fa4572b9d245c48995ebd38d60ca125acc88e65dd067e882bb89404b00510d1 || exit /b 18
call :construct "native-out\Mosaic-Win64-App-Compiler.exe" "source\calculator.hlir" "native-out\Mosaic Calculator.exe" 1af73a588a7081dbf06c19998874084c64462a219bf9effdd6b0a63df6df3a15 || exit /b 19
call "BUILD-MSS-SOURCES.cmd" || exit /b 37
copy /b "calculator-assets\glyph-masks.bin" "native-out\glyph-masks.bin" >nul || exit /b 20
copy /b "calculator-assets\mosaic-rainbow-sun.ico" "native-out\mosaic-rainbow-sun.ico" >nul || exit /b 21
call :hash "native-out\glyph-masks.bin" d7fcee3ab33fa18ca18f4e6360a8085cef1b4bf00e5ce98812af4fe57b475179 || exit /b 22
call :hash "native-out\mosaic-rainbow-sun.ico" 75daf1543a11ad5d054a05904c962e528898a5ea5f544ca9d7520e8d3448e665 || exit /b 23
exit /b 0

+:construct
set "object=native-out\assembly\%~n2"
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -File "Construct-Native.ps1" -Mode Source -InputSource "%~2" -OutputDirectory "%object%" -Evaluator "native-out\constructor\vm-2.exe" -Compiler "%~1" || exit /b 1
call :hash "%object%\product.exe" "%~4" || exit /b 2
copy /b "%object%\product.exe" "%~3" >nul || exit /b 3
echo Built %~3
exit /b 0

:compile
"%~1" < "%~2" > "%~3.partial" 2> "%~3.stderr.txt"
if errorlevel 1 exit /b 1
call :hash "%~3.partial" "%~4" || exit /b 2
move /y "%~3.partial" "%~3" >nul || exit /b 3
echo Built %~3
exit /b 0

:hash
"%SystemRoot%\System32\certutil.exe" -hashfile "%~1" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x /c:"%~2" >nul
if errorlevel 1 (
  echo REFUSED: file identity differs for "%~1".
  exit /b 1
)
exit /b 0
