[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$KitDirectory,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$InputSource
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$paths = $ExecutionContext.SessionState.Path
$kit = $paths.GetUnresolvedProviderPathFromPSPath($KitDirectory)
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$status = 1

function Invoke-Mosaic([string]$Program, [byte[]]$Data, [string]$Receipt) {
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $Program
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $info
    $output = New-Object System.IO.MemoryStream
    try {
        if (-not $proc.Start()) { throw "Could not start $Program" }
        $stderr = $proc.StandardError.ReadToEndAsync()
        $copy = $proc.StandardOutput.BaseStream.CopyToAsync($output)
        $proc.StandardInput.BaseStream.Write($Data, 0, $Data.Length)
        $proc.StandardInput.Close()
        $proc.WaitForExit()
        $null = $copy.GetAwaiter().GetResult()
        $diagnostic = $stderr.GetAwaiter().GetResult()
        if ($proc.ExitCode -or $diagnostic) {
            throw "$Program exited $($proc.ExitCode). $diagnostic"
        }
        $bytes = $output.ToArray()
        [IO.File]::WriteAllBytes($Receipt, $bytes)
        return ,$bytes
    } finally {
        $output.Dispose()
        $proc.Dispose()
    }
}

function Invoke-Compile([string]$Path, [string]$Name) {
    $result = Join-Path $out $Name
    New-Item -ItemType Directory -Path $result -ErrorAction Stop | Out-Null
    $units = Join-Path $kit 'native-out/mss-sources'
    $source = [IO.File]::ReadAllBytes($Path)
    [IO.File]::WriteAllBytes((Join-Path $result 'source.mcct'), $source)
    $ir = Invoke-Mosaic (Join-Path $kit 'native-out/MCCTFrontend.exe') $source (Join-Path $result 'lowered.hlir')
    $tapeInput = [byte[]](@(84) + $source + @(0) + $ir)
    $tape = Invoke-Mosaic $adapter $tapeInput (Join-Path $result 'lexical-tape.bin')
    $admitted = Invoke-Mosaic (Join-Path $units 'wasm-native-admission-w010/product.exe') $tape (Join-Path $result 'admission.bin')
    $eventBytes = $admitted.Length - 8
    if ($eventBytes -lt 32 -or $eventBytes % 32 -ne 0) { throw 'Malformed admission result' }
    $depth = [BitConverter]::ToUInt64($admitted, $eventBytes)
    if ($depth -lt 1 -or $depth -gt 32) { throw 'Unexpected scalar call depth' }
    $events = New-Object byte[] $eventBytes
    [Array]::Copy($admitted, $events, $eventBytes)
    [IO.File]::WriteAllBytes((Join-Path $result 'semantic-events.bin'), $events)
    $rows = Invoke-Mosaic (Join-Path $units 'wasm-native-wasm-lowering/product.exe') $events (Join-Path $result 'body-plan.bin')
    if (-not $rows.Length -or $rows.Length % 16 -ne 0) { throw 'Malformed native body plan' }
    $headerInput = [byte[]](@(76) + [BitConverter]::GetBytes([uint64]($rows.Length / 16)) + $source)
    $header = Invoke-Mosaic $adapter $headerInput (Join-Path $result 'layout-header.bin')
    $plan = Invoke-Mosaic (Join-Path $units 'wasm-native-layout-w010/product.exe') ([byte[]]($header + $rows)) (Join-Path $result 'plan.bin')
    $null = Invoke-Mosaic (Join-Path $units 'wasm-native-wasm-assembler/product.exe') $plan (Join-Path $result 'module.wasm')
    Write-Host "Built $Name module.wasm from MCCT source."
}

try {
    $build = Join-Path $kit 'Construct-Native.ps1'
    $converter = Join-Path $out 'source-adapter'
    $authorSource = Join-Path $PSScriptRoot 'wasm-scalar-source.hlir'
    $vm = Join-Path $kit 'native-out/constructor/vm-2.exe'
    $compiler = Join-Path $kit 'native-out/MosaicCompiler.exe'
    $powershell = Join-Path $env:SystemRoot 'System32/WindowsPowerShell/v1.0/powershell.exe'
    & $powershell -NoProfile -File $build -Mode Source -InputSource $authorSource -OutputDirectory $converter -Evaluator $vm -Compiler $compiler
    if ($LASTEXITCODE) { throw 'Could not rebuild the scalar source adapter' }
    $adapter = Join-Path $converter 'product.exe'
    if ($InputSource) {
        Invoke-Compile ($paths.GetUnresolvedProviderPathFromPSPath($InputSource)) 'custom'
    } else {
        foreach ($name in @('adoption', 'base', 'build', 'curation', 'ui')) {
            Invoke-Compile (Join-Path $kit "source/mss/universal-ui-$name.mcct") $name
        }
    }
    $status = 0
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "SCALAR_WASM_BUILD_EXIT=$status`r`n")
}
exit $status
