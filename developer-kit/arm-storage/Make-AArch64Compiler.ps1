param(
    [Parameter(Mandatory)][string]$BaseSource,
    [Parameter(Mandatory)][string]$OutputSource
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$paths = $ExecutionContext.SessionState.Path
$base = [IO.File]::ReadAllBytes($paths.GetUnresolvedProviderPathFromPSPath($BaseSource))
$sha = [Security.Cryptography.SHA256]::Create()
try {
    $pin = [BitConverter]::ToString($sha.ComputeHash($base)).Replace('-', '').ToLowerInvariant()
} finally {
    $sha.Dispose()
}
if ($pin -cne '63da2adfd5983bc42ca79ceb6234439b49cac7e7c823735247312e7c08df36fa') {
    throw 'Unexpected Mosaic Compiler source'
}
$newline = [string][char]10
$script:compiler = [Text.Encoding]::ASCII.GetString($base).Replace(([string][char]13 + [char]10), $newline)

function Index-Once([string]$Token) {
    $index = $script:compiler.IndexOf($Token, [StringComparison]::Ordinal)
    if ($index -lt 0 -or $index -ne $script:compiler.LastIndexOf($Token, [StringComparison]::Ordinal)) {
        throw "Compiler seam mismatch $Token"
    }
    return $index
}

function Replace-Once([string]$From, [string]$To) {
    $at = Index-Once $From
    $script:compiler = $script:compiler.Remove($at, $From.Length).Insert($at, $To)
}

function Bind-Target([string]$Start, [string]$Next, [string]$Fragment) {
    $at = Index-Once $Start
    $end = Index-Once $Next
    if ($end -le $at) { throw "Compiler seam order differs at $Start" }
    $body = [IO.File]::ReadAllText((Join-Path $PSScriptRoot $Fragment))
    $script:compiler = $script:compiler.Remove($at, $end - $at).Insert($at, $body + $newline)
}

Bind-Target ' (fn rex ' ' (fn reg_arg ' 'a64-lowering.hlir.part'
Bind-Target ' (fn binary ' ' (fn expr_slot ' 'a64-expressions.hlir.part'
Bind-Target ' (fn epilogue ' ' (fn lowerbody ' 'a64-frame.hlir.part'
Bind-Target ' (fn addrreg ' ' (fn normalized_index ' 'a64-capsule.hlir.part'
Replace-Once '(call patch framefix size (u64 8))' '(call framepatch framefix size)'
Replace-Once ('       (assign discard (call b (u64 72)))' + $newline +
              '       (assign discard (call b (u64 247)))' + $newline +
              '       (assign discard (call b (u64 208))))') '       (assign discard (call inst (u64 2854224864))))'
Replace-Once '(call pe_header)' '(call capsule_header)'
# Use the bounded caller-owned arena for both small and wide static modules.
Replace-Once '(put dyn enabled (u64 0) (u64 1))' '(put dyn enabled (u64 0) (u64 0))'
Replace-Once '(arena vr 71 ' '(arena vr 512 '
[IO.File]::WriteAllText($paths.GetUnresolvedProviderPathFromPSPath($OutputSource), $script:compiler, [Text.Encoding]::ASCII)
