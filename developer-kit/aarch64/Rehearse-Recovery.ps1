[CmdletBinding()]
param([string]$BuildDirectory, [string]$OutputDirectory, [string]$QemuDirectory)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Native-Stream.ps1')
if (-not $BuildDirectory) { $BuildDirectory = Join-Path (Split-Path -Parent $PSScriptRoot) 'aarch64-out' }
if (-not $QemuDirectory) { $QemuDirectory = Join-Path $env:ProgramFiles 'qemu' }
$paths = $ExecutionContext.SessionState.Path
$build = $paths.GetUnresolvedProviderPathFromPSPath($BuildDirectory)
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $build 'qemu-recovery' }
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$qemu = Join-Path $QemuDirectory 'qemu-system-aarch64.exe'
$kernel = Join-Path $build 'kernel8.img'
$commitKernel = Join-Path $build 'kernel8-commit.img'
$format = Join-Path $build 'format-recovery-sector/product.exe'
New-Item -ItemType Directory $out | Out-Null
$observations = New-Object 'System.Collections.Generic.List[object]'
$sha = [Security.Cryptography.SHA256]::Create()
$status = 1

function Digest([byte[]]$Data) {
    return [BitConverter]::ToString($sha.ComputeHash($Data)).Replace('-', '').ToLowerInvariant()
}

function Hex([byte[]]$Bytes) {
    return [BitConverter]::ToString($Bytes).Replace('-', '').ToLowerInvariant()
}

function Payload([byte[]]$Bytes) {
    if ($Bytes.Length -lt 1 -or $Bytes.Length -gt 512) { throw 'File extent outside recovery profile' }
    $sector = New-Object byte[] 512
    [Array]::Copy($Bytes, $sector, $Bytes.Length)
    return ,$sector
}

function Record-Sector([uint64]$Kind, [uint64]$Mode, [uint64]$Generation, [uint64]$Transaction, [byte[]]$Bytes) {
    $wire = New-Object byte[] 568
    $key = [BitConverter]::ToUInt64([Text.Encoding]::ASCII.GetBytes('MSS.FILE'), 0)
    $words = [uint64[]]@($Kind, $Mode, $Generation, $Transaction, $key, $Bytes.Length, 1)
    for ($i = 0; $i -lt $words.Length; $i++) {
        [Array]::Copy([BitConverter]::GetBytes($words[$i]), 0, $wire, 8 * $i, 8)
    }
    [Array]::Copy((Payload $Bytes), 0, $wire, 56, 512)
    $record = Invoke-NativeStream $format $wire
    if ($record.Length -ne 512) { throw 'Native formatter did not emit one sector' }
    return ,$record
}

function Put-Sector([byte[]]$Disk, [int]$Lba, [byte[]]$Sector) {
    if ($Lba -lt 0 -or 512 * ($Lba + 1) -gt $Disk.Length -or $Sector.Length -ne 512) {
        throw 'Invalid sector transfer'
    }
    [Array]::Copy($Sector, 0, $Disk, 512 * $Lba, 512)
}

function Set-Intent([byte[]]$Disk, [int]$Mode, [int]$Base, [int]$Transaction, [byte[]]$Next) {
    Put-Sector $Disk 16 (Record-Sector 0 $Mode $Base $Transaction $Next)
    Put-Sector $Disk 17 (Payload $Next)
}

function Set-Generation([byte[]]$Disk, [int]$Slot, [int]$Generation, [int]$Transaction, [byte[]]$Bytes) {
    Put-Sector $Disk $Slot (Record-Sector 1 0 $Generation $Transaction $Bytes)
    Put-Sector $Disk ($Slot + 1) (Payload $Bytes)
}

function Expect-Head([string]$Result, [uint64]$Generation, [byte[]]$Bytes) {
    return @("MSS $Result VERIFIED", ('MSS HEAD ' + $Generation.ToString('x16')), ('MSS FILE ' + (Hex $Bytes)), 'MSS TERMINAL PASS')
}

function Invoke-Guest([string]$Controller, [string]$Name, [byte[]]$Before, [byte[]]$ExpectedDisk,
                      [string[]]$ExpectedTail, [switch]$WriteEnabled) {
    $occurrence = Join-Path (Join-Path $out $Controller.ToLowerInvariant()) $Name
    New-Item -ItemType Directory $occurrence | Out-Null
    $card = Join-Path $occurrence 'sd.img'
    $traceFile = Join-Path $occurrence 'serial.log'
    [IO.File]::WriteAllBytes($card, $Before)
    $selectedKernel = if ($WriteEnabled) { $commitKernel } else { $kernel }
    $cardArguments = if ($Controller -ceq 'EMMC2') {
        '-drive if=none,id=card,format=raw,file=sd.img,cache=writethrough -device sd-card,drive=card,bus=/generic-sdhci/sd-bus'
    } else {
        '-drive if=sd,format=raw,file=sd.img,cache=writethrough'
    }
    $arguments = '-M raspi4b -display none -monitor none -nic none -no-reboot -serial stdio ' +
        '-kernel "' + $selectedKernel + '" ' + $cardArguments
    $settings = New-Object Diagnostics.ProcessStartInfo
    $settings.FileName = $qemu
    $settings.Arguments = $arguments
    $settings.WorkingDirectory = $occurrence
    $settings.UseShellExecute = $false
    $settings.CreateNoWindow = $true
    $settings.RedirectStandardOutput = $true
    $settings.RedirectStandardError = $true
    $guest = New-Object Diagnostics.Process
    $guest.StartInfo = $settings
    $lineEnd = [string][char]13 + [char]10
    $expected = (@('MSS R011 AARCH64 BCM2711 PL011 PASS', "MSS SDHCI $Controller", 'MSS SDHCI CARD READY') + $ExpectedTail) -join $lineEnd
    $terminal = $ExpectedTail[-1]
    $terminalPattern = '(?m)^MSS (HOLD |TERMINAL PASS|CUT )[^' + [char]13 + ']*' + $lineEnd
    $complete = $false
    $started = $false
    $serial = New-Object IO.MemoryStream
    $buffer = New-Object byte[] 4096
    try {
        $started = $guest.Start()
        if (-not $started) { throw "Could not start $Name" }
        $stderr = $guest.StandardError.ReadToEndAsync()
        $stdout = $guest.StandardOutput.BaseStream
        $pending = $stdout.ReadAsync($buffer, 0, $buffer.Length)
        $clock = [Diagnostics.Stopwatch]::StartNew()
        while ($clock.ElapsedMilliseconds -lt 15000) {
            if (-not $pending.Wait(35)) { continue }
            $received = $pending.GetAwaiter().GetResult()
            if (-not $received) { break }
            $serial.Write($buffer, 0, $received)
            if ($serial.Length -gt 8192) { throw "$Name produced oversized serial output" }
            $trace = [Text.Encoding]::ASCII.GetString($serial.ToArray())
            if ($trace.EndsWith($terminal + $lineEnd, [StringComparison]::Ordinal)) {
                $complete = $true
                break
            }
            if ($trace -match $terminalPattern) { break }
            $pending = $stdout.ReadAsync($buffer, 0, $buffer.Length)
        }
    } finally {
        if ($started -and -not $guest.HasExited) { $guest.Kill(); $guest.WaitForExit() }
        [IO.File]::WriteAllBytes($traceFile, $serial.ToArray())
        if ($started) {
            [IO.File]::WriteAllText((Join-Path $occurrence 'stderr.log'), $stderr.GetAwaiter().GetResult())
        }
        $serial.Dispose()
        $guest.Dispose()
    }
    if (-not $complete -or [IO.File]::ReadAllText($traceFile) -cne ($expected + $lineEnd)) {
        throw "$Name guest terminal differs. See $occurrence"
    }
    $after = [IO.File]::ReadAllBytes($card)
    $digest = Digest $after
    if ($digest -cne (Digest $ExpectedDisk)) { throw "$Name wrote unexpected disk bytes" }
    $observations.Add([pscustomobject]@{
        controller=$Controller; name=$Name; serial=$ExpectedTail; initial_sha256=(Digest $Before); final_sha256=$digest
        write_enabled=[bool]$WriteEnabled; expected_bytes_match=$true; terminal=$terminal
    })
    Write-Host "$Controller $Name passed."
    return ,$after
}

function Invoke-RecoveryCases([string]$Controller) {
    New-Item -ItemType Directory (Join-Path $out $Controller.ToLowerInvariant()) | Out-Null
    $old = [Text.Encoding]::ASCII.GetBytes('first retained Mosaic file')
    $next = [Text.Encoding]::ASCII.GetBytes('replacement Mosaic file with a different extent')
    $last = [Text.Encoding]::ASCII.GetBytes('third Mosaic file')
    $blank = New-Object byte[] 512
    $basis = New-Object byte[] 2097152
    Set-Intent $basis 1 1 77 $next
    Set-Generation $basis 64 1 1 $old

    $expected = [byte[]]$basis.Clone()
    Set-Generation $expected 66 2 77 $next
    $committed = Invoke-Guest $Controller '01-publish' $basis $expected (Expect-Head 'COMMIT' 2 $next) -WriteEnabled
    $null = Invoke-Guest $Controller '02-restart-same-transaction' $committed $committed (Expect-Head 'REPLAY' 2 $next) -WriteEnabled

    $writeThird = [byte[]]$committed.Clone()
    Set-Intent $writeThird 1 2 78 $last
    $thirdExpected = [byte[]]$writeThird.Clone()
    Set-Generation $thirdExpected 64 3 78 $last
    $third = Invoke-Guest $Controller '03-alternate-slot' $writeThird $thirdExpected (Expect-Head 'COMMIT' 3 $last) -WriteEnabled
    $null = Invoke-Guest $Controller '04-recover-newest-bytes' $third $third (Expect-Head 'RECOVER' 3 $last)

    $interrupted = [byte[]]$basis.Clone()
    Set-Intent $interrupted 3 1 77 $next
    Put-Sector $interrupted 66 (Record-Sector 1 0 5 99 $next)
    $invalidated = [byte[]]$interrupted.Clone()
    Put-Sector $invalidated 66 $blank
    $afterInvalidation = Invoke-Guest $Controller '05-stop-after-invalidation' $interrupted $invalidated @('MSS CUT BEFORE_PAYLOAD') -WriteEnabled
    $null = Invoke-Guest $Controller '06-restart-after-invalidation' $afterInvalidation $afterInvalidation (Expect-Head 'RECOVER' 1 $old)

    Set-Intent $interrupted 2 1 77 $next
    Set-Intent $invalidated 2 1 77 $next
    Put-Sector $invalidated 67 (Payload $next)
    $afterPayload = Invoke-Guest $Controller '07-stop-after-payload' $interrupted $invalidated @('MSS CUT BEFORE_COMMIT') -WriteEnabled
    $null = Invoke-Guest $Controller '08-restart-after-payload' $afterPayload $afterPayload (Expect-Head 'RECOVER' 1 $old)

    $tornHeader = [byte[]]$committed.Clone()
    $tornHeader[66*512 + 507] = $tornHeader[66*512 + 507] -bxor 1
    $null = Invoke-Guest $Controller '09-torn-commit-fallback' $tornHeader $tornHeader (Expect-Head 'RECOVER' 1 $old)

    $tornFile = [byte[]]$committed.Clone()
    $tornFile[67*512 + 1] = $tornFile[67*512 + 1] -bxor 1
    $null = Invoke-Guest $Controller '10-torn-payload-fallback' $tornFile $tornFile (Expect-Head 'RECOVER' 1 $old)

    $conflict = [byte[]]$basis.Clone()
    Set-Generation $conflict 66 1 66 $next
    $null = Invoke-Guest $Controller '11-same-generation-conflict' $conflict $conflict @('MSS HOLD GENERATION_CONFLICT')

    $lost = [byte[]]$tornFile.Clone()
    $lost[65*512] = $lost[65*512] -bxor 1
    $null = Invoke-Guest $Controller '12-both-generations-invalid' $lost $lost @('MSS HOLD NO_RECOVERABLE_HEAD')

    $foreign = [byte[]]$basis.Clone()
    $foreign[16*512] = 0
    $null = Invoke-Guest $Controller '13-unrecognized-medium' $foreign $foreign @('MSS HOLD MEDIA_IDENTITY') -WriteEnabled

    $replayConflict = [byte[]]$committed.Clone()
    Set-Intent $replayConflict 1 1 77 $last
    $null = Invoke-Guest $Controller '14-replay-identity-conflict' $replayConflict $replayConflict @('MSS HOLD GENERATION_CONFLICT') -WriteEnabled
}

try {
    if ([IO.File]::ReadAllText((Join-Path $build 'TERMINAL.txt')).Trim() -cne 'AARCH64_BUILD_EXIT=0') {
        throw 'The AArch64 build did not complete'
    }
    $qemuHash = Digest ([IO.File]::ReadAllBytes($qemu))
    if ($qemuHash -cne 'f4ccb59031c56e5f5e8beb1c4f247db4ccfcd1b70f7c75a8cf7f01f0db027efd') {
        throw 'QEMU AArch64 provider identity differs from the rehearsal profile'
    }
    Invoke-RecoveryCases 'ARASAN'
    Invoke-RecoveryCases 'EMMC2'
    [pscustomobject]@{
        profile='R012 Raspberry Pi 4 model, BCM2711 Arasan and EMMC2 sector recovery'
        authority_effect='NONE'; qemu_sha256=$qemuHash
        kernel_sha256=(Digest ([IO.File]::ReadAllBytes($kernel)))
        commit_kernel_sha256=(Digest ([IO.File]::ReadAllBytes($commitKernel)))
        occurrences=$observations.ToArray()
    } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $out 'RECEIPT.json') -Encoding UTF8
    $status = 0
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    $sha.Dispose()
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "AARCH64_REHEARSAL_EXIT=$status" + [Environment]::NewLine)
}
exit $status
