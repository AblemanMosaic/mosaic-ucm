[CmdletBinding()]
param([string]$KitDirectory, [string]$OutputDirectory)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Native-Stream.ps1')
if (-not $KitDirectory) { $KitDirectory = Split-Path -Parent $PSScriptRoot }
$paths = $ExecutionContext.SessionState.Path
$kit = $paths.GetUnresolvedProviderPathFromPSPath($KitDirectory)
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $kit 'aarch64-out' }
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
New-Item -ItemType Directory -Path $out | Out-Null
$ps51 = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
$tools = Join-Path $kit 'native-out'
$status = 1

try {
    $compiler = Join-Path $tools 'MosaicCompiler.exe'
    $evaluator = Join-Path $tools 'constructor/vm-2.exe'
    foreach ($tool in 'assemble-a64', 'format-recovery-sector') {
        $source = Join-Path $PSScriptRoot ($tool + '.hlir')
        $arguments = @('-Mode', 'Source', '-InputSource', $source, '-OutputDirectory',
                       (Join-Path $out $tool), '-Evaluator', $evaluator, '-Compiler', $compiler)
        & $ps51 -NoProfile -File (Join-Path $kit 'Construct-Native.ps1') @arguments
        if ($LASTEXITCODE) { throw "MoMeCom construction failed for $tool" }
    }
    $json = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'boot-a64.recipe.json'))
    $owner = Join-Path $tools 'constructor/owner-json.exe'
    $deck = Invoke-NativeStream $owner ([byte[]](@(74) + $json))
    [IO.File]::WriteAllBytes((Join-Path $out 'boot-a64.deck'), $deck)
    $assembler = Join-Path $out 'assemble-a64/product.exe'
    $kernel = Invoke-NativeStream $assembler ([byte[]]($deck + @(0)))
    $commitKernel = Invoke-NativeStream $assembler ([byte[]]($deck + @(1)))
    if ($kernel.Length -lt 4096 -or $kernel.Length -gt 65536) { throw 'AArch64 raw image extent differs' }
    if ($commitKernel.Length -ne $kernel.Length) { throw 'AArch64 profile extent differs' }
    [IO.File]::WriteAllBytes((Join-Path $out 'kernel8.img'), $kernel)
    [IO.File]::WriteAllBytes((Join-Path $out 'kernel8-commit.img'), $commitKernel)
    $status = 0
    Write-Host 'Built the AArch64 recipe assembler, recovery formatter, and raw BCM2711 image through MoMeCom.'
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "AARCH64_BUILD_EXIT=$status" + [Environment]::NewLine)
}
exit $status
