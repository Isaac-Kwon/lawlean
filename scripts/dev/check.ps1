# SPDX-License-Identifier: Apache-2.0
# All checks: pytest, lake build, Lean validation suite. Works from the main checkout and from a worktree.
# Python: $env:LAWLEAN_PYTHON, else .venv of this checkout, else .venv of the main checkout.
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$env:PYTHONUTF8 = '1'

$py = $env:LAWLEAN_PYTHON
if (-not $py) {
    $common = (git -C $root rev-parse --git-common-dir)
    if (-not [IO.Path]::IsPathRooted($common)) { $common = Join-Path $root $common }
    foreach ($base in @($root, (Split-Path -Parent ([IO.Path]::GetFullPath($common))))) {
        foreach ($rel in '.venv\Scripts\python.exe', '.venv/bin/python') {
            $c = Join-Path $base $rel
            if (-not $py -and (Test-Path $c)) { $py = $c }
        }
    }
}
if (-not $py) { Write-Host 'check: no .venv found; create one or set LAWLEAN_PYTHON'; exit 1 }

function Invoke-Step($name, $dir, [scriptblock]$cmd) {
    Write-Host "== $name"
    Push-Location $dir
    try { & $cmd; $code = $LASTEXITCODE } finally { Pop-Location }
    if ($code -ne 0) { Write-Host "check: $name failed ($code)"; exit $code }
}

Invoke-Step 'SPDX headers' $root { & $py scripts\dev\spdx.py --check }
Invoke-Step 'pytest' $root { & $py -m pytest tests -q }
Invoke-Step 'lake build' (Join-Path $root 'lean') { lake build }
if (Test-Path (Join-Path $root 'scripts\dev\validate_lean.py')) {
    Invoke-Step 'Lean validation' $root { & $py scripts\dev\validate_lean.py }
}
Write-Host 'check: OK'
exit 0
