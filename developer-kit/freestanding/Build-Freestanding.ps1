[CmdletBinding()]
param(
    [string]$KitDirectory,
    [string]$OutputDirectory
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$paths = $ExecutionContext.SessionState.Path
if (-not $KitDirectory) { $KitDirectory = Split-Path -Parent $PSScriptRoot }
$kit = $paths.GetUnresolvedProviderPathFromPSPath($KitDirectory)
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $kit 'freestanding-out' }
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$tools = Join-Path $kit 'native-out'
$construct = Join-Path $kit 'Construct-Native.ps1'
$ps51 = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$status = 1

function Invoke-Mosaic([string]$Program, [byte[]]$Data, [string]$Result) {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $Program
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $info
    $receiving = New-Object System.IO.MemoryStream
    try {
        if (-not $proc.Start()) { throw "Could not start $Program" }
        $stderr = $proc.StandardError.ReadToEndAsync()
        $copy = $proc.StandardOutput.BaseStream.CopyToAsync($receiving)
        $proc.StandardInput.BaseStream.Write($Data, 0, $Data.Length)
        $proc.StandardInput.Close()
        $proc.WaitForExit()
        $null = $copy.GetAwaiter().GetResult()
        $diagnostic = $stderr.GetAwaiter().GetResult()
        if ($proc.ExitCode -or $diagnostic) { throw "$Program exited $($proc.ExitCode). $diagnostic" }
        $bytes = $receiving.ToArray()
        [IO.File]::WriteAllBytes($Result, $bytes)
        return ,$bytes
    } finally {
        $receiving.Dispose()
        $proc.Dispose()
    }
}

function Build-Source([string]$Id, [string]$Source, [string]$Kind, [string]$Backend) {
    $folder = Join-Path $out $Id
    & $ps51 -NoProfile -File $construct -Mode Source -InputSource $Source -SourceKind $Kind -OutputDirectory $folder -Evaluator (Join-Path $tools 'constructor/vm-2.exe') -Compiler $Backend
    if ($LASTEXITCODE) { throw "MoMeCom construction failed for $Id" }
    return (Join-Path $folder 'product.exe')
}

function Bytes([string]$Relative) {
    return ,[IO.File]::ReadAllBytes((Join-Path $kit $Relative))
}

function U64s([uint64[]]$Values) {
    $data = New-Object byte[] (8 * $Values.Length)
    for ($i = 0; $i -lt $Values.Length; $i++) {
        [Array]::Copy([BitConverter]::GetBytes($Values[$i]), 0, $data, 8 * $i, 8)
    }
    return ,$data
}

function Frame([string]$Magic, [uint64[]]$Words, [byte[]]$Body) {
    $data = New-Object byte[] 512
    $literal = [Text.Encoding]::ASCII.GetBytes($Magic)
    $header = [byte[]]($literal + (U64s $Words))
    if ($header.Length + $Body.Length -gt $data.Length) { throw 'Fixture frame exceeds one sector' }
    [Array]::Copy($header, $data, $header.Length)
    [Array]::Copy($Body, 0, $data, $header.Length, $Body.Length)
    return ,$data
}

function Write-BootFixtures([string]$Packer) {
    $sha = [Security.Cryptography.SHA256]::Create()
    $requests = New-Object System.IO.MemoryStream
    $receipts = New-Object System.IO.MemoryStream
    try {
        $jstar = Join-Path $PSScriptRoot 'jstar-fixtures'
        $cases = @(
            @{Op=1; Frame=(Bytes 'fixture/substrate/preflight-valid.input'); Result=(U64s @(0))},
            @{Op=1; Frame=(Bytes 'fixture/substrate/preflight-expired.input'); Result=(U64s @(2))},
            @{Op=1; Frame=(Bytes 'fixture/substrate/preflight-wrong-generation.input'); Result=(U64s @(3))},
            @{Op=2; Frame=[byte[]]@(0,2,0,0,1); Result=(U64s @(32))},
            @{Op=2; Frame=[byte[]]@(3,6,0,7,8); Result=(U64s @(96))},
            @{Op=2; Frame=[byte[]]@(3,6,0,7,9); Result=(U64s @(99))},
            @{Op=3; Frame=(Bytes 'native-journal/publish/head-preflight.input'); Result=[byte[]]@(2)},
            @{Op=3; Frame=(Bytes 'native-journal/receive/head-reconcile.input'); Result=[byte[]]@(4)},
            @{Op=4; Frame=(Bytes 'fixture/terminal.frame'); Result=(Bytes 'fixture/terminal.summary')},
            @{Op=5; Frame=[IO.File]::ReadAllBytes((Join-Path $jstar 'scheduler.input')); Result=[IO.File]::ReadAllBytes((Join-Path $jstar 'scheduler.output'))},
            @{Op=6; Frame=[IO.File]::ReadAllBytes((Join-Path $jstar 'effect.input')); Result=[IO.File]::ReadAllBytes((Join-Path $jstar 'effect.output'))}
        )
        for ($i = 0; $i -lt $cases.Length; $i++) {
            $slot = $i + 1
            $spec = $cases[$i]
            if ($spec.Op -eq 4) {
                if ($spec.Frame.Length -ne 1768 -or $spec.Result.Length -ne 160) { throw 'Unexpected R065 fixture extent' }
                $request = Frame 'MSSREQ01' @($spec.Op, $spec.Frame.Length, $slot) (U64s @(16))
                $digest = $sha.ComputeHash([byte[]]($request + $spec.Frame))
            } else {
                $request = Frame 'MSSREQ01' @($spec.Op, $spec.Frame.Length, $slot) $spec.Frame
                $digest = $sha.ComputeHash($request)
            }
            $receipt = Frame 'MSSRCPT1' @($slot, $spec.Op, $spec.Result.Length) ([byte[]]($digest + $spec.Result))
            $requests.Write($request, 0, $request.Length)
            $receipts.Write($receipt, 0, $receipt.Length)
        }
        $detached = New-Object byte[] 2048
        [Array]::Copy($cases[8].Frame, $detached, $cases[8].Frame.Length)
        $null = Invoke-Mosaic $Packer ([byte[]](@(68) + $requests.ToArray() + $detached)) (Join-Path $out 'requests.seed.img')
        [IO.File]::WriteAllBytes((Join-Path $out 'expected.receipts'), $receipts.ToArray())
    } finally {
        $sha.Dispose()
        $requests.Dispose()
        $receipts.Dispose()
    }
}

try {
    $source = Join-Path $out 'freestanding-compiler.hlir'
    & $ps51 -NoProfile -File (Join-Path $PSScriptRoot 'Make-FreestandingCompiler.ps1') -BaseSource (Join-Path $kit 'source/toolchain/win64-growable-compiler-v1.hlir') -OutputSource $source
    if ($LASTEXITCODE) { throw 'Could not bind the freestanding compiler source' }
    $mocom = Join-Path $tools 'MosaicCompiler.exe'
    $backend = Build-Source 'abi-compiler' $source HLIR $mocom
    $linker = Build-Source 'efi-linker' (Join-Path $PSScriptRoot 'link-efi.hlir') HLIR $mocom
    $packer = Build-Source 'media-packer' (Join-Path $PSScriptRoot 'pack-media.hlir') HLIR $mocom
    $parts = @(
        (Build-Source 'r059-preflight' (Join-Path $kit 'source/kernel/r059-framed.mcct') Module $backend),
        (Build-Source 'r065-r072-storage' (Join-Path $PSScriptRoot 'storage-lifecycle.mcct') Project $backend),
        (Build-Source 'mfs-head' (Join-Path $kit 'source/mfs-head-decision.hlir') HLIR $backend),
        (Build-Source 'sha256' (Join-Path $kit 'source/toolchain/mosaic-sha256-v3.hlir') HLIR $backend),
        (Build-Source 'r065-journal-reader' (Join-Path $kit 'source/r065-reader-win64.hlir') HLIR $backend),
        (Build-Source 'jstar-r048-scheduler' (Join-Path $kit 'source/mss/jstar-r048-scheduler.hlir') HLIR $backend),
        (Build-Source 'jstar-r048-effect' (Join-Path $kit 'source/mss/jstar-r048-effect.hlir') HLIR $backend)
    )
    $recipe = [IO.File]::ReadAllBytes((Join-Path $PSScriptRoot 'boot-x64.recipe.json'))
    $deck = Invoke-Mosaic (Join-Path $tools 'constructor/owner-json.exe') ([byte[]](@(74) + $recipe)) (Join-Path $out 'boot-x64.deck')
    $blobs = [byte[][]]::new($parts.Length + 1)
    $blobs[0] = $deck
    for ($i = 0; $i -lt $parts.Length; $i++) { $blobs[$i + 1] = [IO.File]::ReadAllBytes($parts[$i]) }
    $header = U64s @(foreach ($blob in $blobs) { $blob.Length })
    $stream = New-Object System.IO.MemoryStream
    try {
        $stream.Write($header, 0, $header.Length)
        foreach ($blob in $blobs) { $stream.Write($blob, 0, $blob.Length) }
        $image = Invoke-Mosaic $linker $stream.ToArray() (Join-Path $out 'BOOTX64.EFI')
    } finally {
        $stream.Dispose()
    }
    $prefix = Invoke-Mosaic $packer ([byte[]](@(69) + $image)) (Join-Path $out 'esp.prefix')
    $esp = [IO.File]::Open((Join-Path $out 'esp.img'), [IO.FileMode]::CreateNew)
    try {
        $esp.Write($prefix, 0, $prefix.Length)
        $esp.SetLength(8388608)
    } finally {
        $esp.Dispose()
    }
    Write-BootFixtures $packer
    $status = 0
    Write-Host 'Built BOOTX64.EFI, FAT16 ESP and the disposable request image from source.'
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "FREESTANDING_BUILD_EXIT=$status`r`n")
}
exit $status
