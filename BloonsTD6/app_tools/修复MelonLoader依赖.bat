@echo off
chcp 65001 >nul
setlocal
set "GAME=D:\SteamLibrary\steamapps\common\BloonsTD6"
set "PLUGIN_DIR=%GAME%\MelonLoader\Dependencies\Il2CppAssemblyGenerator\Cpp2IL\Plugins"
set "MIRROR=https://ghfast.top/https://github.com"
set "URL=%MIRROR%/SamboyCoding/Cpp2IL/releases/download/2022.1.0-pre-release.21/Cpp2IL.Plugin.StrippedCodeRegSupport.dll"

echo ========================================
echo  修复 MelonLoader 依赖下载失败
echo ========================================

tasklist /FI "IMAGENAME eq BloonsTD6.exe" | find /I "BloonsTD6.exe" >nul
if not errorlevel 1 (
  echo [!] 请先完全关闭 Bloons TD 6 再运行。
  pause
  exit /b 1
)

if not exist "%GAME%\MelonLoader" (
  echo 未找到 MelonLoader，请先运行 安装桥接.bat
  pause
  exit /b 1
)

if not exist "%PLUGIN_DIR%" mkdir "%PLUGIN_DIR%"

set "CPP_DIR=%GAME%\MelonLoader\Dependencies\Il2CppAssemblyGenerator\Cpp2IL"
set "CPP_URL=%MIRROR%/SamboyCoding/Cpp2IL/releases/download/2022.1.0-pre-release.21/Cpp2IL-2022.1.0-pre-release.21-Windows.exe"

echo [1/2] 下载 Cpp2IL.Plugin.StrippedCodeRegSupport.dll ...
curl.exe -L --connect-timeout 30 --max-time 180 -o "%PLUGIN_DIR%\Cpp2IL.Plugin.StrippedCodeRegSupport.dll" "%URL%"
if errorlevel 1 (
  echo 插件下载失败
  pause
  exit /b 1
)

echo [2/2] 下载正确的 Windows Cpp2IL.exe ...
curl.exe -L --connect-timeout 30 --max-time 300 -o "%CPP_DIR%\Cpp2IL.exe" "%CPP_URL%"
if errorlevel 1 (
  echo Cpp2IL.exe 下载失败
  pause
  exit /b 1
)

for %%A in ("%CPP_DIR%\Cpp2IL.exe") do echo Cpp2IL.exe = %%~zA bytes
echo.
echo 完成。请重新启动游戏。
echo 若仍报错，把 MelonLoader\Latest.log 末尾发我。
echo.
pause
endlocal
