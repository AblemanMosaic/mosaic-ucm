param(
    [Parameter(Mandatory)][string]$BaseSource,
    [Parameter(Mandatory)][string]$OutputSource
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$path = $ExecutionContext.SessionState.Path
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $base = [IO.File]::ReadAllBytes($path.GetUnresolvedProviderPathFromPSPath($BaseSource))
    $pin = [BitConverter]::ToString($sha.ComputeHash($base)).Replace('-', '').ToLowerInvariant()
} finally {
    $sha.Dispose()
}
if ($pin -cne '63da2adfd5983bc42ca79ceb6234439b49cac7e7c823735247312e7c08df36fa') {
    throw 'Unexpected Win64 Mosaic Compiler source'
}
$script:compiler = [Text.Encoding]::ASCII.GetString($base).Replace("`r`n", "`n")

function Replace-Once([string]$From, [string]$To) {
    $a = $script:compiler.IndexOf($From, [StringComparison]::Ordinal)
    $b = $script:compiler.LastIndexOf($From, [StringComparison]::Ordinal)
    if ($a -lt 0 -or $a -ne $b) { throw "Compiler seam mismatch $From" }
    $script:compiler = $script:compiler.Remove($a, $From.Length).Insert($a, $To)
}

$fragment = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'capsule-backend.hlir.part')).Replace("`r`n", "`n")
Replace-Once ' (fn normalized_index ' ($fragment + "`n (fn normalized_index ")
Replace-Once '  (assign discard (call runtime))' '  (assign discard (call capsule_runtime))'
Replace-Once '  (assign discard (call fix (get st entryfix (u64 0)) (get funs offset f)))' '  (require (eq (get dyn enabled (u64 0)) (u64 0)) 29)'
Replace-Once '  (return (call pe_header)))))' '  (return (call capsule_header f)))))'

$original = @'
  (if (and (and (eq (get tr extent f) (u64 15)) (eq (call part f (u64 0) (u64 8)) (u64 7160553491792159086))) (eq (call part f (u64 8) (u64 7)) (u64 32199663644863855))) (block
   (put dyn enabled (u64 0) (u64 1))) (block))
'@
Replace-Once ($original.Replace("`r`n", "`n")) '  (put dyn enabled (u64 0) (u64 0))'

$entryGuard = @'
  ; Before allocating any local frame, keep the native stack within 64 KiB.
  (assign discard (call mov (u64 11) (u64 15)))
  (assign discard (call imm (u64 5) (u64 11) (u64 65536)))
  (assign discard (call rr (u64 57) (u64 4) (u64 11) (u64 1)))
  (assign discard (call halt (u64 130) (u64 15)))
  (assign framefix (call frame))
'@
Replace-Once '  (assign framefix (call frame))' ($entryGuard.Replace("`r`n", "`n"))
[IO.File]::WriteAllText($path.GetUnresolvedProviderPathFromPSPath($OutputSource), $script:compiler, [Text.Encoding]::ASCII)
