function Invoke-NativeStream([string]$Program, [byte[]]$Data) {
    $settings = New-Object Diagnostics.ProcessStartInfo
    $settings.FileName = $Program
    $settings.UseShellExecute = $false
    $settings.CreateNoWindow = $true
    $settings.RedirectStandardInput = $true
    $settings.RedirectStandardOutput = $true
    $settings.RedirectStandardError = $true
    $process = New-Object Diagnostics.Process
    $process.StartInfo = $settings
    $result = New-Object IO.MemoryStream
    try {
        if (-not $process.Start()) { throw "Could not start $Program" }
        $errors = $process.StandardError.ReadToEndAsync()
        $output = $process.StandardOutput.BaseStream.CopyToAsync($result)
        $process.StandardInput.BaseStream.Write($Data, 0, $Data.Length)
        $process.StandardInput.Close()
        $process.WaitForExit()
        $null = $output.GetAwaiter().GetResult()
        $diagnostic = $errors.GetAwaiter().GetResult()
        if ($process.ExitCode -or $diagnostic) {
            throw "$Program exited $($process.ExitCode). $diagnostic"
        }
        return ,$result.ToArray()
    } finally {
        $process.Dispose()
        $result.Dispose()
    }
}
