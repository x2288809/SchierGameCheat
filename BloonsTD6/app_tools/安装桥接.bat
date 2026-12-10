@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

set "GAME=D:\SteamLibrary\steamapps\common\BloonsTD6"
set "SETUP=%~dp0_setup"
set "DOTNET=%SETUP%\dotnet\dotnet.exe"
set "MIRROR=https://ghfast.top/https://github.com"

echo ========================================
echo  BTD6 桥接安装（加钱/锁钱真正可用）
echo ========================================
echo 游戏目录: %GAME%
echo.

if not exist "%GAME%\BloonsTD6.exe" (
  echo 找不到游戏，请确认路径: %GAME%
  pause
  exit /b 1
)

tasklist /FI "IMAGENAME eq BloonsTD6.exe" | find /I "BloonsTD6.exe" >nul
if not errorlevel 1 (
  echo [!] 请先完全关闭 Bloons TD 6，然后重新运行本脚本。
  pause
  exit /b 1
)

if not exist "%SETUP%" mkdir "%SETUP%"

echo [1/5] 下载 MelonLoader ...
if not exist "%SETUP%\MelonLoader.x64.zip" (
  curl.exe -L --connect-timeout 30 -o "%SETUP%\MelonLoader.x64.zip" "%MIRROR%/LavaGang/MelonLoader/releases/download/v0.7.3/MelonLoader.x64.zip"
  if errorlevel 1 (
    echo 下载 MelonLoader 失败
    pause
    exit /b 1
  )
)

echo [2/5] 下载 BTD Mod Helper ...
if not exist "%SETUP%\Btd6ModHelper.dll" (
  curl.exe -L --connect-timeout 30 -o "%SETUP%\Btd6ModHelper.dll" "%MIRROR%/gurrenm3/BTD-Mod-Helper/releases/download/3.6.14/Btd6ModHelper.dll"
  if errorlevel 1 (
    echo 下载 Mod Helper 失败
    pause
    exit /b 1
  )
)

echo [3/5] 安装 MelonLoader 到游戏目录 ...
powershell -NoProfile -Command "Expand-Archive -LiteralPath '%SETUP%\MelonLoader.x64.zip' -DestinationPath '%GAME%' -Force"
if errorlevel 1 (
  echo 解压失败
  pause
  exit /b 1
)
if not exist "%GAME%\Mods" mkdir "%GAME%\Mods"
copy /Y "%SETUP%\Btd6ModHelper.dll" "%GAME%\Mods\Btd6ModHelper.dll" >nul

echo [4/5] 准备编译工具 ...
if not exist "%DOTNET%" (
  echo 下载便携 .NET 8 SDK（首次较慢）...
  curl.exe -L --connect-timeout 30 -o "%SETUP%\dotnet-sdk.zip" "https://builds.dotnet.microsoft.com/dotnet/Sdk/8.0.404/dotnet-sdk-8.0.404-win-x64.zip"
  if errorlevel 1 (
    echo 下载 SDK 失败。也可手动安装 .NET 8 SDK 后重试。
    pause
    exit /b 1
  )
  powershell -NoProfile -Command "Expand-Archive -LiteralPath '%SETUP%\dotnet-sdk.zip' -DestinationPath '%SETUP%\dotnet' -Force"
)

echo [5/5] 编译并部署桥接 DLL ...
"%DOTNET%" build "%~dp0bridge\SchierBTD6Bridge.csproj" -c Release -p:BTD6_ROOT="%GAME%"
if errorlevel 1 (
  echo 编译失败。请确认 MelonLoader 已解压且存在:
  echo   %GAME%\MelonLoader\net6\MelonLoader.dll
  pause
  exit /b 1
)
copy /Y "%~dp0bridge\bin\SchierBTD6Bridge.dll" "%GAME%\Mods\SchierBTD6Bridge.dll" >nul

echo.
echo ========================================
echo  安装完成
echo ========================================
echo 1. 启动 Bloons TD 6（第一次 MelonLoader 会黑屏生成文件，可能要几分钟）
echo 2. 进关卡后打开 启动修改器.bat
echo 3. 状态显示「通道：桥接（可用）」后即可加钱/锁钱
echo.
pause
endlocal
