@echo off
setlocal EnableExtensions DisableDelayedExpansion
if "%~1"=="" goto :usage
if "%~2"=="" goto :usage
if not "%~3"=="" goto :usage
set "source=%~f1"
set "extension=%~x1"
set "out=%~f2"
set "kit=%~dp0"
set "constructor=%kit%native-out\constructor"
if not exist "%source%" exit /b 2
if exist "%out%" exit /b 3
if not exist "%constructor%\lower-tree.exe" exit /b 4
if not exist "%constructor%\vm-2.exe" exit /b 4
if not exist "%constructor%\render.exe" exit /b 4
if not exist "%kit%native-out\MosaicCompiler.exe" exit /b 4
mkdir "%out%" || exit /b 5
call :build
set "status=%errorlevel%"
> "%out%\TERMINAL.txt" echo GECK_BUILD_EXIT=%status%
exit /b %status%

:build
if /i "%extension%"==".mcct" (
  copy /b "%source%" "%out%\input.mcct" >nul || exit /b 10
  "%kit%native-out\MCCTFrontend.exe" < "%out%\input.mcct" > "%out%\input.hlir" 2> "%out%\frontend.stderr"
  if errorlevel 1 exit /b 21
) else (
  copy /b "%source%" "%out%\input.hlir" >nul || exit /b 10
)
copy /b "%kit%constructor\plan.mode"+"%out%\input.hlir" "%out%\plan-input.bin" >nul || exit /b 11
copy /b "%kit%constructor\trivia.mode"+"%out%\input.hlir" "%out%\trivia-input.bin" >nul || exit /b 12
"%constructor%\lower-tree.exe" < "%out%\plan-input.bin" > "%out%\plan.bin" 2> "%out%\lower-plan.stderr"
if errorlevel 1 exit /b 13
"%constructor%\lower-tree.exe" < "%out%\trivia-input.bin" > "%out%\trivia.bin" 2> "%out%\lower-trivia.stderr"
if errorlevel 1 exit /b 14
"%constructor%\vm-2.exe" < "%out%\plan.bin" > "%out%\result.bin" 2> "%out%\evaluate.stderr"
if errorlevel 1 exit /b 15
copy /b "%out%\plan.bin"+"%out%\result.bin"+"%out%\trivia.bin" "%out%\render-input.bin" >nul || exit /b 16
"%constructor%\render.exe" < "%out%\render-input.bin" > "%out%\source.hlir" 2> "%out%\render.stderr"
if errorlevel 1 exit /b 17
"%SystemRoot%\System32\fc.exe" /b "%out%\input.hlir" "%out%\source.hlir" > "%out%\source-compare.txt"
if errorlevel 1 exit /b 18
"%kit%native-out\MosaicCompiler.exe" < "%out%\source.hlir" > "%out%\product.partial" 2> "%out%\compile.stderr"
if errorlevel 1 exit /b 19
move /y "%out%\product.partial" "%out%\product.exe" >nul || exit /b 20
exit /b 0

:usage
echo Usage: GECK-BUILD.cmd source.hlir-or-mcct fresh-output-directory
exit /b 1
