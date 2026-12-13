$ErrorActionPreference = "Stop"

$root = $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & $launcher.Source -3 -m venv (Join-Path $root ".venv")
    } else {
        $launcher = Get-Command python -ErrorAction SilentlyContinue
        if (-not $launcher) {
            throw "Python 3 is required. Install Python 3 and rerun setup.ps1."
        }
        & $launcher.Source -m venv (Join-Path $root ".venv")
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the .venv virtual environment."
    }
}

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "The virtual environment was not created at $python."
}

& $python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"
if ($LASTEXITCODE -ne 0) {
    throw "Python 3.10 or newer is required."
}

& $python -c "import trimesh, manifold3d, matplotlib, shapely; assert 'manifold' in trimesh.boolean.engines_available"
if ($LASTEXITCODE -ne 0) {
    & $python -m pip install -r (Join-Path $root "requirements.txt")
    if ($LASTEXITCODE -ne 0) {
        throw "Could not install CAD dependencies from requirements.txt."
    }
}

Write-Host "CAD environment ready: $python"

# OpenSCAD: portable copy in tools\openscad (no admin needed)
$scadExe = Get-ChildItem (Join-Path $root "tools\openscad") -Filter openscad.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $scadExe) {
    $base = "https://files.openscad.org/snapshots"
    $page = (Invoke-WebRequest -UseBasicParsing "$base/").Content
    $zipName = [regex]::Matches($page, 'OpenSCAD-20\d\d\.\d\d\.\d\d-x86-64\.zip') | ForEach-Object { $_.Value } | Sort-Object -Unique | Select-Object -Last 1
    if (-not $zipName) { throw "Could not find an OpenSCAD snapshot zip." }
    $tmp = Join-Path $env:TEMP $zipName
    Invoke-WebRequest -UseBasicParsing "$base/$zipName" -OutFile $tmp
    $expected = ((Invoke-WebRequest -UseBasicParsing "$base/$zipName.sha256").Content -split '\s+')[0]
    if ((Get-FileHash $tmp -Algorithm SHA256).Hash -ne $expected.ToUpper()) { throw "OpenSCAD download hash mismatch." }
    Expand-Archive $tmp (Join-Path $root "tools\openscad") -Force
    Remove-Item $tmp
    $scadExe = Get-ChildItem (Join-Path $root "tools\openscad") -Filter openscad.exe -Recurse | Select-Object -First 1
    Write-Host "Update openscad.launchPath in .vscode\settings.json to: $($scadExe.FullName)"
}
Write-Host "OpenSCAD ready: $($scadExe.FullName)"
