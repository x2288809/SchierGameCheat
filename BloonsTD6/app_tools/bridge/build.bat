@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not defined BTD6_ROOT set BTD6_ROOT=D:\SteamLibrary\steamapps\common\BloonsTD6

where dotnet >nul 2>&1
if errorlevel 1 (
  echo dotnet SDK not found. Install .NET 6+ SDK, or open the csproj in Visual Studio.
  exit /b 1
)

echo Building against BTD6_ROOT=%BTD6_ROOT%
dotnet build SchierBTD6Bridge.csproj -c Release -p:BTD6_ROOT="%BTD6_ROOT%"
if errorlevel 1 (
  echo BUILD FAILED
  echo Ensure MelonLoader + BTD Mod Helper are installed, and HintPaths in the csproj match your folder.
  exit /b 1
)

echo BUILD OK: %~dp0bin\SchierBTD6Bridge.dll
echo Copy to: %BTD6_ROOT%\Mods\
endlocal
