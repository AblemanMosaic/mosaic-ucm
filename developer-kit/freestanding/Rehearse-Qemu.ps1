[CmdletBinding()]
param(
    [string]$BuildDirectory,
    [string]$OutputDirectory,
    [string]$QemuDirectory = (Join-Path $env:ProgramFiles 'qemu')
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$paths = $ExecutionContext.SessionState.Path
if (-not $BuildDirectory) { $BuildDirectory = Join-Path (Split-Path -Parent $PSScriptRoot) 'freestanding-out' }
$build = $paths.GetUnresolvedProviderPathFromPSPath($BuildDirectory)
if (-not $OutputDirectory) { $OutputDirectory = Join-Path $build 'qemu-rehearsal' }
$out = $paths.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$qemuRoot = $paths.GetUnresolvedProviderPathFromPSPath($QemuDirectory)
if ($qemuRoot -match '[,"\r\n]') { throw 'The QEMU provider path needs a plain local folder name' }
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$qemu = Join-Path $qemuRoot 'qemu-system-x86_64.exe'
$firmware = Join-Path $qemuRoot 'share/edk2-x86_64-code.fd'
$vars = Join-Path $qemuRoot 'share/edk2-i386-vars.fd'
$status = 1
$sha = [Security.Cryptography.SHA256]::Create()
$observations = @()

function Digest([byte[]]$Data) {
    return [BitConverter]::ToString($sha.ComputeHash($Data)).Replace('-', '').ToLowerInvariant()
}

function Assert-Identity([string]$File, [string]$Expected) {
    if ((Digest ([IO.File]::ReadAllBytes($File))) -cne $Expected) { throw "Unexpected provider identity $File" }
}

function New-Instance([string]$Name, [byte[]]$Disk) {
    $dir = Join-Path $out $Name
    New-Item -ItemType Directory -Path $dir -ErrorAction Stop | Out-Null
    [IO.File]::Copy((Join-Path $build 'esp.img'), (Join-Path $dir 'esp.img'))
    [IO.File]::Copy($vars, (Join-Path $dir 'vars.fd'))
    [IO.File]::WriteAllBytes((Join-Path $dir 'requests.img'), $Disk)
    return $dir
}

function Invoke-Guest([string]$Dir, [string]$Name, [int]$Exit, [string[]]$Expected) {
    $serial = "$Name.serial"
    $fw = $firmware.Replace('\', '/')
    $info = New-Object System.Diagnostics.ProcessStartInfo
    $info.FileName = $qemu
    $info.WorkingDirectory = $Dir
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.Arguments = "-machine pc,accel=tcg -m 192 -smp 1 -nic none -display none -monitor none -no-reboot -serial file:$serial " +
        "-drive `"if=pflash,format=raw,unit=0,readonly=on,file=$fw`" " +
        '-drive if=pflash,format=raw,unit=1,file=vars.fd -drive if=ide,format=raw,index=0,file=requests.img ' +
        '-drive if=none,format=raw,readonly=on,file=esp.img,id=esp -device virtio-blk-pci,drive=esp,bootindex=1 ' +
        '-device isa-debug-exit,iobase=0xf4,iosize=4'
    [IO.File]::WriteAllText((Join-Path $Dir "$Name.command.txt"), $info.FileName + "`n" + $info.Arguments)
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $info
    $timedOut = $false
    try {
        if (-not $proc.Start()) { throw 'QEMU did not start' }
        $stdout = $proc.StandardOutput.ReadToEndAsync()
        $stderr = $proc.StandardError.ReadToEndAsync()
        if (-not $proc.WaitForExit(40000)) {
            $timedOut = $true
            $proc.Kill()
        }
        $proc.WaitForExit()
        [IO.File]::WriteAllText((Join-Path $Dir "$Name.stdout"), $stdout.GetAwaiter().GetResult())
        [IO.File]::WriteAllText((Join-Path $Dir "$Name.stderr"), $stderr.GetAwaiter().GetResult())
        if ($timedOut -or $proc.ExitCode -ne $Exit) {
            throw "$Name guest returned $($proc.ExitCode), timeout $timedOut, expected $Exit"
        }
    } finally {
        $proc.Dispose()
    }
    $log = [IO.File]::ReadAllText((Join-Path $Dir $serial)).Replace("`r", "")
    $actual = @($log -split "`n" | Where-Object { $_.StartsWith('MSS ', [StringComparison]::Ordinal) })
    if (($actual -join "`n") -cne ($Expected -join "`n")) {
        throw "$Name guest serial record differs"
    }
    return [pscustomobject]@{name=$Name; exit=$Exit; serial=$actual; serial_sha256=(Digest ([IO.File]::ReadAllBytes((Join-Path $Dir $serial))))}
}

try {
    if ([IO.File]::ReadAllText((Join-Path $build 'TERMINAL.txt')).Trim() -cne 'FREESTANDING_BUILD_EXIT=0') {
        throw 'The freestanding build did not complete'
    }
    Assert-Identity $qemu '57448131c0fbaed74e059ab0f12b97d6ec278c0215330e585004102859a2be71'
    Assert-Identity $firmware '33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a'
    Assert-Identity $vars '5d2ac383371b408398accee7ec27c8c09ea5b74a0de0ceea6513388b15be5d1e'
    $disk = [IO.File]::ReadAllBytes((Join-Path $build 'requests.seed.img'))
    $receipts = [IO.File]::ReadAllBytes((Join-Path $build 'expected.receipts'))
    if ($disk.Length -ne 65536 -or $receipts.Length -ne 5632) { throw 'Unexpected test media extent' }
    $expected = [byte[]]$disk.Clone()
    [Array]::Copy($receipts, 0, $expected, 65 * 512, $receipts.Length)
    $blankHash = Digest $disk
    $expectedHash = Digest $expected
    $booted = @('MSS R010 X64 EXIT_BOOT_SERVICES PASS', 'MSS KERNEL CR3 GDT IDT WX PASS', 'MSS KERNEL PIT IRQ0 PASS')
    $cases = @('00', '02', '03', '20', '60', '63', '02', '04', '04', '00', '00')
    $store = @($booted) + @(for ($i=0; $i -lt $cases.Length; $i++) { "MSS STORE $($i+1) $($cases[$i])" }) + @('MSS TERMINAL PASS')
    $replay = @($booted) + @(for ($i=0; $i -lt $cases.Length; $i++) { "MSS REPLAY $($i+1) $($cases[$i])" }) + @('MSS TERMINAL PASS')

    $primary = New-Instance 'primary' $disk
    $observations += Invoke-Guest $primary 'cold' 33 $store
    Assert-Identity (Join-Path $primary 'requests.img') $expectedHash
    Write-Host 'Cold boot stored eleven exact receipts, including R065 journal and R048 scheduler and effect results.'
    $observations += Invoke-Guest $primary 'restart' 33 $replay
    Assert-Identity (Join-Path $primary 'requests.img') $expectedHash
    Write-Host 'Cold restart recognized all eleven receipts and preserved the entire disk.'

    $conflict = [byte[]]$expected.Clone()
    $offset = 65 * 512 + 32
    $conflict[$offset] = $conflict[$offset] -bxor 1
    $conflictHash = Digest $conflict
    $poisoned = New-Instance 'conflict' $conflict
    $observations += Invoke-Guest $poisoned 'conflict' 37 ($booted + @('MSS HOLD RECEIPT_CONFLICT'))
    Assert-Identity (Join-Path $poisoned 'requests.img') $conflictHash

    $malformed = [byte[]]$disk.Clone()
    $malformed[512] = 0
    $malformedHash = Digest $malformed
    $invalid = New-Instance 'malformed' $malformed
    $observations += Invoke-Guest $invalid 'malformed' 35 ($booted + @('MSS HOLD REQUEST_FRAME'))
    Assert-Identity (Join-Path $invalid 'requests.img') $malformedHash

    $torn = [byte[]]$expected.Clone()
    $journalByte = 16 * 512 + 1767
    $torn[$journalByte] = $torn[$journalByte] -bxor 1
    $tornHash = Digest $torn
    $tornDir = New-Instance 'torn-journal' $torn
    $recognised = $replay[0..($booted.Length + 7)]
    $observations += Invoke-Guest $tornDir 'torn-journal' 35 ($recognised + @('MSS HOLD RUNTIME_REFUSAL'))
    Assert-Identity (Join-Path $tornDir 'requests.img') $tornHash
    Write-Host 'Receipt conflicts, malformed requests and a corrupted journal held without disk changes.'

    [pscustomobject]@{
        profile='R010 QEMU PC x86-64 freestanding'; authority_effect='NONE'
        seed_sha256=$blankHash; committed_and_restarted_sha256=$expectedHash
        conflict_preserved_sha256=$conflictHash; malformed_preserved_sha256=$malformedHash; torn_journal_preserved_sha256=$tornHash
        efi_sha256=(Digest ([IO.File]::ReadAllBytes((Join-Path $build 'BOOTX64.EFI'))))
        cases=$cases; occurrences=$observations
    } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $out 'RECEIPT.json') -Encoding UTF8
    $status = 0
} catch {
    [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    $sha.Dispose()
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "FREESTANDING_REHEARSAL_EXIT=$status`r`n")
}
exit $status
