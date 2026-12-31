# File and process transport only. All transformations run as Mosaic compiler products.
function Invoke-MosaicStream {
    param([string]$Tool, [string[]]$Sources, [string]$Destination)
    $start = [Diagnostics.ProcessStartInfo]::new()
    $start.FileName = (Resolve-Path -LiteralPath $Tool).Path
    $start.UseShellExecute = $false
    $start.CreateNoWindow = $true
    $start.RedirectStandardInput = $true
    $start.RedirectStandardOutput = $true
    $result = [IO.MemoryStream]::new()
    $worker = [Diagnostics.Process]::Start($start)
    try {
        $drain = $worker.StandardOutput.BaseStream.CopyToAsync($result)
        try {
            foreach ($source in $Sources) {
                $file = [IO.File]::OpenRead((Resolve-Path -LiteralPath $source).Path)
                try { $file.CopyTo($worker.StandardInput.BaseStream) } finally { $file.Dispose() }
            }
        } finally { $worker.StandardInput.Close() }
        if (!$worker.WaitForExit(120000)) { $worker.Kill(); throw "Timed out building $Destination" }
        $drain.GetAwaiter().GetResult() | Out-Null
        if ($worker.ExitCode -ne 0 -or !$result.Length) { throw "$Tool refused $Destination with code $($worker.ExitCode)" }
        [IO.File]::WriteAllBytes($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination), $result.ToArray())
    } finally { $result.Dispose(); $worker.Dispose() }
}
