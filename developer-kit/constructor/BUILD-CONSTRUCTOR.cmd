@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0.." || exit /b 1
if not exist "native-out" (popd & exit /b 2)
mkdir "native-out\constructor" || (popd & exit /b 3)
set "stage=native-out\constructor"
set "seed=bootstrap\MosaicCompiler.exe"
set "powershell=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
call :construct
set "status=%errorlevel%"
> "%stage%\TERMINAL.txt" echo CONSTRUCTION_EXIT=%status%
popd
exit /b %status%

:construct
call :hash "%seed%" 5b760bd1e4c6b07352c6a15867fc8b2e06ab1994e0a87571b71459febb6ab423 || exit /b 10
call :compile "%seed%" "constructor\evaluator-seed.hlir" "%stage%\seed-vm.exe" f6af9d1d540d536953b211d8047e1c889b549e30f54d147fc32f91f183f73750 || exit /b 11
call :compile "%seed%" "constructor\decoder-seed.hlir" "%stage%\decoder.exe" 52dc7d722e41c38856936aa9d8003d7f49d81ab42928f579cc7713c2e3ab7802 || exit /b 12
call :compile "%seed%" "constructor\render-tree.hlir" "%stage%\render.exe" da4c646772916c26a4aed3565865447515440084d00fa659470004332c7aa555 || exit /b 13
call :compile "%seed%" "constructor\select-recipe.hlir" "%stage%\select-recipe.exe" 172252903a53c82dad6a1a4e3f9adfab06ce438a0f2035944750810b1d579e09 || exit /b 14
call :compile "%seed%" "constructor\partition-source.hlir" "%stage%\partition-source.exe" e7c8d17a11adc5657e72f31218b8fef46c9599f371bdf1b7202cc334e0784f8d || exit /b 15
call :compile "%seed%" "constructor\lower-tree.hlir" "%stage%\lower-tree.exe" b91572b7fec105c7db41301c6ea7094c78ca7ac27b3ada539aba5c4e3501e1fa || exit /b 16
call :compile "%seed%" "constructor\owner-json.hlir" "%stage%\owner-json.exe" 0555cdd63b08ad6a76233623bc2c8f1f025e715561177fc7698191224baeb540 || exit /b 17
"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Owner -OutputDirectory "%stage%\owner-inputs" || exit /b 18
echo Projected exact owner JSON into native MoMeCom source decks.

"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Evaluator -OutputDirectory "%stage%\gen-1" -Evaluator "%stage%\seed-vm.exe" || exit /b 20
call :hash "%stage%\gen-1\source.hlir" 58fa197a64342d3891ad74de65c99b686cf372834e24a4d4ebc6b79df4088b03 || exit /b 21
call :compile "%seed%" "%stage%\gen-1\source.hlir" "%stage%\vm-1.exe" f6af9d1d540d536953b211d8047e1c889b549e30f54d147fc32f91f183f73750 || exit /b 22
"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Evaluator -OutputDirectory "%stage%\gen-2" -Evaluator "%stage%\vm-1.exe" || exit /b 23
call :hash "%stage%\gen-2\source.hlir" 58fa197a64342d3891ad74de65c99b686cf372834e24a4d4ebc6b79df4088b03 || exit /b 24
call :compile "%seed%" "%stage%\gen-2\source.hlir" "%stage%\vm-2.exe" f6af9d1d540d536953b211d8047e1c889b549e30f54d147fc32f91f183f73750 || exit /b 25
echo Reconstructed two Mosaic-native evaluator generations from the owner model.

"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Compiler -OutputDirectory "%stage%\historical" -Evaluator "%stage%\vm-2.exe" || exit /b 30
call :hash "%stage%\historical\source.hlir" c3e0d0fdabee2275a63ef666eff37a6c38d415403371fb960594133db0be3ea3 || exit /b 31
call :compile "%seed%" "%stage%\historical\source.hlir" "%stage%\MoCom-R025-Win64.exe" f7a607ca102852e170b8860678fa6bd4b344f9c8851c1c4852643b85fd1b9b0f || exit /b 32
call :compile "%stage%\MoCom-R025-Win64.exe" "%stage%\historical\source.hlir" "%stage%\MoCom-R025.elf" 230d78282c3ab76484fefe14fc2f63d55fb56eb70f9fe590f16852c63772fb02 || exit /b 33
"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Compiler -Style 1 -OutputDirectory "%stage%\balanced" -Evaluator "%stage%\vm-2.exe" || exit /b 34
call :hash "%stage%\balanced\source.hlir" 8372b5ae91301ee3d03fbec15908e38622dadb6596e05fe3eacb02380d8096b2 || exit /b 35
call :compile "%stage%\MoCom-R025-Win64.exe" "%stage%\balanced\source.hlir" "%stage%\MoCom-R025-balanced.elf" 581c9a5c67f3d4eb4e4d8b5ac70d1384df0e0945e9ec0ef77359eeefa5a14fb5 || exit /b 36
echo Reconstructed both historical Mosaic Compiler owner styles and their exact ELF outputs.

"%powershell%" -NoProfile -File "Construct-Native.ps1" -Mode Source -InputSource "source\toolchain\win64-growable-compiler-v1.hlir" -OutputDirectory "%stage%\win64" -Evaluator "%stage%\vm-2.exe" -Compiler "%seed%" || exit /b 40
call :hash "%stage%\win64\product.exe" 5b760bd1e4c6b07352c6a15867fc8b2e06ab1994e0a87571b71459febb6ab423 || exit /b 41
copy /b "%stage%\win64\product.exe" "native-out\MosaicCompiler.exe" >nul || exit /b 42
call :compile "native-out\MosaicCompiler.exe" "%stage%\win64\source.hlir" "%stage%\MoCom-self-rebuilt.exe" 5b760bd1e4c6b07352c6a15867fc8b2e06ab1994e0a87571b71459febb6ab423 || exit /b 43
call "GECK-BUILD.cmd" "source\mfs-head-decision.hlir" "%stage%\storage" || exit /b 44
call :hash "%stage%\storage\product.exe" a9c57aaf87e130d64561339d5d853756dfdf7e361ae107a7940b091714e60b12 || exit /b 45
copy /b "%stage%\storage\product.exe" "native-out\MfsHeadDecision.exe" >nul || exit /b 46
exit /b 0

:compile
"%~1" < "%~2" > "%~3.partial" 2> "%~3.stderr"
if errorlevel 1 exit /b 1
call :hash "%~3.partial" "%~4" || exit /b 2
move /y "%~3.partial" "%~3" >nul || exit /b 3
exit /b 0

:hash
"%SystemRoot%\System32\certutil.exe" -hashfile "%~1" SHA256 | "%SystemRoot%\System32\findstr.exe" /i /x /c:"%~2" >nul
if errorlevel 1 (
  echo REFUSED: construction identity differs for "%~1".
  exit /b 1
)
exit /b 0
