@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set GAME=D:\GameProgram\Mad.Games.Tycoon.2
set MANAGED=%GAME%\Mad Games Tycoon 2_Data\Managed
set BEPINEX=%GAME%\BepInEx\core
set OUTDIR=%~dp0bin
set CSC=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe

if not exist "%CSC%" (
  echo CSC not found: %CSC%
  exit /b 1
)

if not exist "%OUTDIR%" mkdir "%OUTDIR%"

"%CSC%" /noconfig /nostdlib+ /nologo /optimize+ /target:library /langversion:5 /utf8output ^
  /out:"%OUTDIR%\SchierBuiltinMod.dll" ^
  /reference:"%MANAGED%\mscorlib.dll" ^
  /reference:"%MANAGED%\netstandard.dll" ^
  /reference:"%MANAGED%\System.dll" ^
  /reference:"%MANAGED%\System.Core.dll" ^
  /reference:"%BEPINEX%\BepInEx.dll" ^
  /reference:"%BEPINEX%\0Harmony.dll" ^
  /reference:"%MANAGED%\Assembly-CSharp.dll" ^
  /reference:"%MANAGED%\UnityEngine.dll" ^
  /reference:"%MANAGED%\UnityEngine.CoreModule.dll" ^
  /reference:"%MANAGED%\UnityEngine.InputLegacyModule.dll" ^
  /reference:"%MANAGED%\UnityEngine.IMGUIModule.dll" ^
  /reference:"%MANAGED%\UnityEngine.UIModule.dll" ^
  /reference:"%MANAGED%\UnityEngine.UI.dll" ^
  Plugin.cs ^
  ModPanel.cs ^
  ConfigurationManagerAttributes.cs ^
  Patches\TimeLockPatch.cs ^
  Patches\EventLockPatch.cs ^
  Patches\ReviewLockPatch.cs ^
  Patches\WorkSpeedPatch.cs ^
  Patches\ThemeFitPatch.cs ^
  Patches\StorageCapacityPatch.cs ^
  Patches\ConfigManagerChinese.cs

if errorlevel 1 (
  echo BUILD FAILED
  exit /b 1
)

echo BUILD OK: %OUTDIR%\SchierBuiltinMod.dll
endlocal
