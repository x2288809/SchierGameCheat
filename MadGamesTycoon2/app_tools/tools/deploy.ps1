#Requires -Version 5.1
param(
    [string]$GameRoot = "D:\GameProgram\Mad.Games.Tycoon.2",
    [switch]$SkipBuild,
    [switch]$RestoreEnglishNpcGames
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Dll = Join-Path $Root "bin\SchierBuiltinMod.dll"

if (-not $SkipBuild) {
    $bat = Join-Path $Root "build.bat"
    & cmd /c "`"$bat`""
    if ($LASTEXITCODE -ne 0) { throw "build.bat failed" }
}

if (-not (Test-Path $Dll)) { throw "Missing $Dll" }

$pluginDir = Join-Path $GameRoot "BepInEx\plugins\SchierBuiltinMod"
New-Item -ItemType Directory -Force -Path $pluginDir | Out-Null
Copy-Item -Force $Dll (Join-Path $pluginDir "SchierBuiltinMod.dll")

# 移除旧 DLL / 旧插件目录，避免重复加载
$oldPluginDir = Join-Path $GameRoot "BepInEx\plugins\MGT2RuntimeMod"
if (Test-Path $oldPluginDir) { Remove-Item -Recurse -Force $oldPluginDir }
$oldBinDll = Join-Path $Root "bin\MGT2RuntimeMod.dll"
if (Test-Path $oldBinDll) { Remove-Item -Force $oldBinDll }

# 清理旧版 AI 名汉化残留
$map = Join-Path $pluginDir "npcGames_CH.map.txt"
if (Test-Path $map) { Remove-Item -Force $map }

if ($RestoreEnglishNpcGames) {
    $dest = Join-Path $GameRoot "Mad Games Tycoon 2_Data\RealismMod\Text\DATA\npcGames.txt"
    $bak = Join-Path $GameRoot "Mad Games Tycoon 2_Data\RealismMod\Text\DATA\npcGames.txt.en.bak"
    if (Test-Path $bak) {
        Copy-Item -Force $bak $dest
        Write-Host "Restored English npcGames.txt from backup"
    } else {
        Write-Host "No npcGames.txt.en.bak found, skip restore"
    }
}

Write-Host "Installed plugin -> $pluginDir"
Write-Host "Done. Restart the game to load the mod."
