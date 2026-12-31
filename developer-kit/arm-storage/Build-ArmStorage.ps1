[CmdletBinding()]
param([string]$KitDirectory, [string]$OutputDirectory)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Native-Stream.ps1')
if (-not $KitDirectory) { $KitDirectory = Split-Path -Parent $PSScriptRoot }
$paths = $ExecutionContext.SessionState.Path
$kit = $paths.GetUnresolvedProviderPathFromPSPath($KitDirectory)
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $kit 'arm-storage-out' }
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
New-Item -ItemType Directory -Path $out | Out-Null
$ps51 = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
$tools = Join-Path $kit 'native-out'
$evaluator = Join-Path $tools 'constructor/vm-2.exe'
$constructor = Join-Path $kit 'Construct-Native.ps1'
$status = 1

function Rebuild([string]$Name, [string]$Source, [string]$Compiler, [string]$SourceKind = 'HLIR') {
    $target = Join-Path $out $Name
    $arguments = @('-Mode', 'Source', '-InputSource', $Source, '-OutputDirectory', $target,
                   '-Evaluator', $evaluator, '-Compiler', $Compiler, '-SourceKind', $SourceKind)
    & $ps51 -NoProfile -File $constructor @arguments
    if ($LASTEXITCODE) { throw "MoMeCom construction failed for $Name" }
    return (Join-Path $target 'product.exe')
}

try {
    $compilerSource = Join-Path $out 'a64-compiler.hlir'
    $baseCompiler = Join-Path $kit 'source/toolchain/win64-growable-compiler-v1.hlir'
    & $ps51 -NoProfile -File (Join-Path $PSScriptRoot 'Make-AArch64Compiler.ps1') -BaseSource $baseCompiler -OutputSource $compilerSource
    if ($LASTEXITCODE) { throw 'AArch64 compiler source binding failed' }
    $hostCompiler = Join-Path $tools 'MosaicCompiler.exe'
    $piSource = Join-Path $PSScriptRoot 'desktop-semantic-kernel.mcct'
    $armCompiler = Rebuild 'a64-compiler' $compilerSource $hostCompiler
    $linker = Rebuild 'a64-storage-linker' (Join-Path $PSScriptRoot 'link-a64-media.hlir') $hostCompiler
    $sources = @(
        @{Name='namespace'; Path=(Join-Path $PSScriptRoot 'mfs-resolve.hlir')},
        @{Name='mfs-head'; Path=(Join-Path $kit 'source/mfs-head-decision.hlir')},
        @{Name='r065-reader'; Path=(Join-Path $kit 'source/r065-reader-win64.hlir')},
        @{Name='r065-append'; Path=(Join-Path $kit 'source/r065-append-win64.hlir')},
        @{Name='spv2-verify'; Path=(Join-Path $kit 'source/mss/semcrys-token-verify.hlir')},
        @{Name='spv2-restore'; Path=(Join-Path $kit 'source/mss/semcrys-token-restore.hlir')},
        @{Name='spv2-pack'; Path=(Join-Path $kit 'source/mss/semcrys-token-pack.hlir')},
        @{Name='blake3'; Path=(Join-Path $kit 'source/leaves/cogk/blake3-stream.hlir')}
    )
    $header = New-Object IO.MemoryStream
    $capsules = New-Object IO.MemoryStream
    try {
        foreach ($row in $sources) {
            $product = Rebuild $row.Name $row.Path $armCompiler
            $capsule = [IO.File]::ReadAllBytes($product)
            $extent = [BitConverter]::GetBytes([uint64]$capsule.Length)
            $header.Write($extent, 0, $extent.Length)
            $capsules.Write($capsule, 0, $capsule.Length)
        }
        $pi = Rebuild 'pi-semantic-kernel' $piSource $armCompiler 'Module'
        $piCapsule = [IO.File]::ReadAllBytes($pi)
        $piExtent = [BitConverter]::GetBytes([uint64]$piCapsule.Length)
        $header.Write($piExtent, 0, $piExtent.Length)
        $capsules.Write($piCapsule, 0, $piCapsule.Length)
        $json = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'guest-a64.recipe.json'))
        $owner = Join-Path $tools 'constructor/owner-json.exe'
        $deck = Invoke-NativeStream $owner ([byte[]](@(74) + $json))
        [IO.File]::WriteAllBytes((Join-Path $out 'guest-a64.deck'), $deck)
        $profiles = @('kernel8.img', 'kernel8-stage.img', 'kernel8-interrupt.img')
        for ($mode = 0; $mode -lt $profiles.Length; $mode++) {
            $wire = [byte[]]($deck + @($mode) + $header.ToArray() + $capsules.ToArray())
            $image = Invoke-NativeStream $linker $wire
            if ($image.Length -lt 4096 -or $image.Length -gt 786432) { throw 'Invalid ARM storage image extent' }
            [IO.File]::WriteAllBytes((Join-Path $out $profiles[$mode]), $image)
        }
    } finally {
        $header.Dispose()
        $capsules.Dispose()
    }
    $status = 0
    Write-Host 'Built the AArch64 compiler, nine native modules and three Pi storage images from source.'
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "ARM_STORAGE_BUILD_EXIT=$status" + [Environment]::NewLine)
}
exit $status
