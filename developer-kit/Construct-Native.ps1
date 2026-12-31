[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Owner', 'Compiler', 'Evaluator', 'Source')][string]$Mode,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$Evaluator,
    [string]$InputSource,
    [string]$Compiler,
    [string]$DeckDirectory,
    [string]$OwnerDirectory,
    [string]$Architecture,
    [ValidateSet('HLIR', 'Module', 'Project')][string]$SourceKind = 'HLIR',
    [ValidateRange(0, 1)][int]$Style = 0
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$kit = $PSScriptRoot
$tools = Join-Path $kit 'native-out/constructor'
$selector = Join-Path $tools 'select-recipe.exe'
$renderer = Join-Path $tools 'render.exe'
$lowerer = Join-Path $tools 'lower-tree.exe'
$partitioner = Join-Path $tools 'partition-source.exe'
$importer = Join-Path $tools 'owner-json.exe'
if (-not $DeckDirectory) { $DeckDirectory = Join-Path $tools 'owner-inputs' }
$DeckDirectory = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($DeckDirectory)
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if ($Evaluator) { $Evaluator = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Evaluator) }
New-Item -ItemType Directory -Path $out -ErrorAction Stop | Out-Null
$status = 1

function Invoke-Mosaic([string]$Program, [byte[]]$Bytes, [string]$Label) {
    $start = New-Object System.Diagnostics.ProcessStartInfo
    $start.FileName = $Program
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $start
    $result = New-Object System.IO.MemoryStream
    try {
        if (-not $process.Start()) { throw "Could not start $Label" }
        $stderr = $process.StandardError.ReadToEndAsync()
        $stdout = $process.StandardOutput.BaseStream.CopyToAsync($result)
        $process.StandardInput.BaseStream.Write($Bytes, 0, $Bytes.Length)
        $process.StandardInput.Close()
        $process.WaitForExit()
        $null = $stdout.GetAwaiter().GetResult()
        $diagnostic = $stderr.GetAwaiter().GetResult()
        if ($process.ExitCode -ne 0 -or $diagnostic.Length) {
            $failure = "$Label exited $($process.ExitCode)`n$diagnostic"
            [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $failure)
            throw $failure
        }
        return ,$result.ToArray()
    } finally {
        $result.Dispose()
        $process.Dispose()
    }
}

function Save-Bytes([string]$Name, [byte[]]$Bytes) {
    [IO.File]::WriteAllBytes((Join-Path $out $Name), $Bytes)
}

function Add-Text([System.IO.Stream]$Stream, [string]$Text) {
    $bytes = [Text.Encoding]::ASCII.GetBytes($Text)
    $Stream.Write($bytes, 0, $bytes.Length)
}

function Invoke-OwnerProjection([string]$Selector, [string]$Name, [byte[][]]$Inputs) {
    $frame = New-Object System.IO.MemoryStream
    try {
        Add-Text $frame "$Selector["
        for ($i = 0; $i -lt $Inputs.Length; $i++) {
            if ($i) { Add-Text $frame ',' }
            $frame.Write($Inputs[$i], 0, $Inputs[$i].Length)
        }
        Add-Text $frame ']'
        $product = Invoke-Mosaic $importer $frame.ToArray() "owner JSON $Name"
        Save-Bytes $Name $product
    } finally {
        $frame.Dispose()
    }
}

function Import-OwnerJson {
    if (-not $OwnerDirectory) { $OwnerDirectory = Join-Path $kit 'authoring/owner' }
    $owner = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OwnerDirectory)
    $corpus = Join-Path $owner 'corpus'
    $seed = Join-Path $owner 'seed'
    if (-not $Architecture) { $Architecture = Join-Path $corpus 'compiler-architecture-v10.json' }
    $architecturePath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Architecture)
    $model = [IO.File]::ReadAllBytes($architecturePath)
    $validator = [IO.File]::ReadAllBytes((Join-Path $seed 'generated-rewrite-validator-v1.json'))
    $vmSpec = [IO.File]::ReadAllBytes((Join-Path $seed 'native-rewrite-vm-v2.json'))
    $evaluation = [IO.File]::ReadAllBytes((Join-Path $seed 'vm-constitution-v1.json'))
    Invoke-OwnerProjection O 'ORDER.txt' @($validator, $model)
    Invoke-OwnerProjection H 'DECLARATIONS.txt' @($validator, $model)
    Invoke-OwnerProjection D 'declarations.deck' @($validator, $model)
    Invoke-OwnerProjection S 'EVALUATOR.txt' @($validator, $vmSpec, $evaluation)
    Invoke-OwnerProjection V 'evaluator.deck' @($validator, $vmSpec, $evaluation)
    foreach ($file in Get-ChildItem -LiteralPath $corpus -Filter '*.json' -File) {
        if ($file.Name -eq 'compiler-architecture-v10.json') { continue }
        $family = $file.BaseName
        if ($family -cnotmatch '^[a-z_]+$') { throw "Invalid recipe family filename $($file.Name)" }
        $name = [Text.Encoding]::ASCII.GetBytes('"' + $family + '"')
        $bytes = [IO.File]::ReadAllBytes($file.FullName)
        Invoke-OwnerProjection F "$family.deck" @($validator, $model, $name, $bytes)
    }
}

function Invoke-Recipe([string]$Name, [string]$Family, [int]$EditionStyle, [byte[]]$Trivia) {
    $deckPath = Join-Path $DeckDirectory "$Family.deck"
    $deck = [IO.File]::ReadAllBytes($deckPath)
    $request = [Text.Encoding]::ASCII.GetBytes("$EditionStyle$Name`n")
    $wire = Invoke-Mosaic $selector ([byte[]]($request + $deck)) "select $Family/$Name"
    $value = Invoke-Mosaic $Evaluator $wire "evaluate $Family/$Name"
    $rendered = Invoke-Mosaic $renderer ([byte[]]($wire + $value + $Trivia)) "render $Family/$Name"
    Save-Bytes "$Family-$Name.plan" $wire
    Save-Bytes "$Family-$Name.result" $value
    Save-Bytes "$Family-$Name.fragment" $rendered
    return ,$rendered
}

function Get-CompilerSource {
    $assembly = New-Object System.IO.MemoryStream
    try {
        $declarations = @(Get-Content -LiteralPath (Join-Path $DeckDirectory 'DECLARATIONS.txt'))
        foreach ($name in $declarations) {
            if ($name -cnotmatch '^[a-z][a-z0-9_]*$') { throw 'Invalid declaration name' }
            $source = Invoke-Recipe $name 'declarations' $Style ([byte[]]@())
            if ($name -eq 'preamble') {
                if ($source.Length -lt 2 -or $source[0] -ne 40 -or $source[-1] -ne 41) {
                    throw 'Compiler preamble did not produce a tree'
                }
                $assembly.Write($source, 0, $source.Length - 1)
            } else {
                Add-Text $assembly "`n "
                $assembly.Write($source, 0, $source.Length)
            }
        }
        foreach ($line in Get-Content -LiteralPath (Join-Path $DeckDirectory 'ORDER.txt')) {
            $name, $family = $line.Split(' ')
            if ($name -cnotmatch '^[a-z][a-z0-9_]*$' -or $family -cnotmatch '^[a-z_]+$') {
                throw 'Malformed compiler rule order'
            }
            $source = Invoke-Recipe $name $family $Style ([byte[]]@())
            Add-Text $assembly "`n "
            $assembly.Write($source, 0, $source.Length)
        }
        Add-Text $assembly ")`n"
        return ,$assembly.ToArray()
    } finally {
        $assembly.Dispose()
    }
}

function Get-EvaluatorSource {
    $assembly = New-Object System.IO.MemoryStream
    $layout = Join-Path $kit 'constructor/evaluator-layout'
    try {
        $open = [IO.File]::ReadAllBytes((Join-Path $layout 'open.bin'))
        $assembly.Write($open, 0, $open.Length)
        foreach ($line in Get-Content -LiteralPath (Join-Path $DeckDirectory 'EVALUATOR.txt')) {
            $ordinal, $name = $line.Split(' ')
            if ($ordinal -cnotmatch '^[0-9]{3}$' -or $name -cnotmatch '^[a-z][a-z0-9_]*$') {
                throw 'Malformed evaluator rule order'
            }
            $gaps = [IO.File]::ReadAllBytes((Join-Path $layout "$ordinal.gaps"))
            $source = Invoke-Recipe $name 'evaluator' 0 $gaps
            $assembly.Write($source, 0, $source.Length)
        }
        $close = [IO.File]::ReadAllBytes((Join-Path $layout 'close.bin'))
        $assembly.Write($close, 0, $close.Length)
        return ,$assembly.ToArray()
    } finally {
        $assembly.Dispose()
    }
}

function Get-PartitionedSource([byte[]]$Original) {
    $cuts = Invoke-Mosaic $partitioner $Original 'partition source'
    if (-not $cuts.Length -or $cuts.Length % 24 -ne 0) { throw 'Malformed partition record' }
    Save-Bytes 'partitions.bin' $cuts
    $assembly = New-Object System.IO.MemoryStream
    $cursor = 0
    try {
        for ($i = 0; $i -lt $cuts.Length; $i += 24) {
            $kind = [BitConverter]::ToUInt64($cuts, $i)
            $start = [BitConverter]::ToUInt64($cuts, $i + 8)
            $stop = [BitConverter]::ToUInt64($cuts, $i + 16)
            if ($start -ne $cursor -or $stop -le $start -or $stop -gt $Original.Length) {
                throw 'Nonconsecutive partition extent'
            }
            $length = [int]($stop - $start)
            if ($kind -eq 0) {
                $assembly.Write($Original, $cursor, $length)
            } elseif ($kind -eq 1) {
                $label = 'slice-{0:D4}' -f [int]($i / 24)
                $wrapped = New-Object byte[] ($length + 2)
                $wrapped[0] = 40
                [Array]::Copy($Original, $cursor, $wrapped, 1, $length)
                $wrapped[-1] = 41
                $plan = Invoke-Mosaic $lowerer ([byte[]](@(80) + $wrapped)) "lower $label"
                $gaps = Invoke-Mosaic $lowerer ([byte[]](@(84) + $wrapped)) "lexical complement $label"
                $value = Invoke-Mosaic $Evaluator $plan "evaluate $label"
                $source = Invoke-Mosaic $renderer ([byte[]]($plan + $value + $gaps)) "render $label"
                if ($source.Length -ne $wrapped.Length -or $source[0] -ne 40 -or $source[-1] -ne 41) {
                    throw "Rendered slice shape differs at $label"
                }
                $assembly.Write($source, 1, $length)
                Save-Bytes "$label.plan" $plan
                Save-Bytes "$label.gaps" $gaps
                Save-Bytes "$label.result" $value
            } else {
                throw 'Unknown native partition role'
            }
            $cursor = [int]$stop
        }
        if ($cursor -ne $Original.Length) { throw 'Incomplete native partition coverage' }
        return ,$assembly.ToArray()
    } finally {
        $assembly.Dispose()
    }
}

try {
    if ($Mode -ne 'Owner' -and -not $Evaluator) { throw 'Evaluator is required for construction' }
    switch ($Mode) {
        'Owner' { Import-OwnerJson }
        'Compiler' { $source = Get-CompilerSource }
        'Evaluator' { $source = Get-EvaluatorSource }
        'Source' {
            if (-not $InputSource) { throw 'InputSource is required for Source mode' }
            $path = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InputSource)
            $original = [IO.File]::ReadAllBytes($path)
            if ($SourceKind -ne 'HLIR') {
                Save-Bytes 'input.mcct' $original
                $frontend = if ($SourceKind -eq 'Project') { 'MCCTLinker.exe' } else { 'MCCTFrontend.exe' }
                $original = Invoke-Mosaic (Join-Path $kit "native-out/$frontend") $original "lower $SourceKind"
            }
            Save-Bytes 'input.hlir' $original
            $source = Get-PartitionedSource $original
            $sha = [Security.Cryptography.SHA256]::Create()
            try {
                $originalHash = [Convert]::ToBase64String($sha.ComputeHash($original))
                $sourceHash = [Convert]::ToBase64String($sha.ComputeHash($source))
                if ($originalHash -ne $sourceHash) {
                    Save-Bytes 'source.hlir' $source
                    throw 'Native reconstruction differs from the source snapshot'
                }
            } finally {
                $sha.Dispose()
            }
        }
    }
    if ($Mode -ne 'Owner') {
        Save-Bytes 'source.hlir' $source
        if ($Compiler) {
            $compilerPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Compiler)
            $product = Invoke-Mosaic $compilerPath $source 'compile generated source'
            Save-Bytes 'product.exe' $product
        }
    }
    $status = 0
} catch {
    if (-not (Test-Path -LiteralPath (Join-Path $out 'FAILURE.txt'))) {
        [IO.File]::WriteAllText((Join-Path $out 'FAILURE.txt'), $_.Exception.Message)
    }
    [Console]::Error.WriteLine($_.Exception.Message)
} finally {
    [IO.File]::WriteAllText((Join-Path $out 'TERMINAL.txt'), "CONSTRUCTION_EXIT=$status`r`n")
}
exit $status
