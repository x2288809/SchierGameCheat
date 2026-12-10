$ErrorActionPreference = "Stop"
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$bridge = Join-Path $root "bridge"
if (-not $env:BTD6_ROOT) { $env:BTD6_ROOT = "D:\SteamLibrary\steamapps\common\BloonsTD6" }

Push-Location $bridge
try {
    & .\build.bat
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    $dll = Join-Path $bridge "bin\SchierBTD6Bridge.dll"
    $dest = Join-Path $env:BTD6_ROOT "Mods"
    if (-not (Test-Path $dest)) { New-Item -ItemType Directory -Path $dest | Out-Null }
    Copy-Item $dll (Join-Path $dest "SchierBTD6Bridge.dll") -Force
    Write-Host "Deployed -> $dest\SchierBTD6Bridge.dll"
}
finally {
    Pop-Location
}
