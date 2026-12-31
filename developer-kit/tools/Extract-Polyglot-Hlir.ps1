param([Parameter(Mandatory)][string]$InputFile, [Parameter(Mandatory)][string]$OutputFile)

$ErrorActionPreference = 'Stop'
$resolve = $ExecutionContext.SessionState.Path
$data = [IO.File]::ReadAllBytes($resolve.GetUnresolvedProviderPathFromPSPath($InputFile))
if ($data.Length -lt 8) { throw 'Truncated Polyglot frame' }
$start = 3
for ($field = 0; $field -lt 3; $field++) {
    $end = [Array]::IndexOf($data, [byte]0, $start)
    if ($end -le $start) { throw 'Missing projected source field' }
    $start = $end + 1
}
$end = [Array]::IndexOf($data, [byte]0, $start)
if ($end -ne ($data.Length - 1) -or $end -le $start -or $data[$start] -ne 40) {
    throw 'Invalid HLIR payload from the Polyglot frontend'
}
$source = New-Object byte[] ($end - $start)
[Array]::Copy($data, $start, $source, 0, $source.Length)
[IO.File]::WriteAllBytes($resolve.GetUnresolvedProviderPathFromPSPath($OutputFile), $source)
