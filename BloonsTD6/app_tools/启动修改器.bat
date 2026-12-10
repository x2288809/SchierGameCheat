@echo off
chcp 65001 >nul
cd /d "%~dp0panel"
if not exist "panel.py" (
  echo 找不到 panel\panel.py
  echo 当前目录: %CD%
  pause
  exit /b 1
)

echo 正在启动 BTD6 修改器...
echo 目录: %CD%
echo.

set "PY_EXE="
set "PY_ARGS="

where py >nul 2>&1
if not errorlevel 1 (
  set "PY_EXE=py"
  set "PY_ARGS=-3"
)

if not defined PY_EXE (
  where python >nul 2>&1
  if not errorlevel 1 set "PY_EXE=python"
)

if not defined PY_EXE if exist "C:\Application\Python\Python311\python.exe" (
  set "PY_EXE=C:\Application\Python\Python311\python.exe"
)
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python312\python.exe" (
  set "PY_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
)
if not defined PY_EXE if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
  set "PY_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
)

if not defined PY_EXE (
  echo 未找到 Python。请安装 Python 3，并勾选 Add python.exe to PATH。
  pause
  exit /b 1
)

echo 使用: %PY_EXE% %PY_ARGS%
"%PY_EXE%" %PY_ARGS% -c "import tkinter; print('tkinter OK')"
if errorlevel 1 (
  echo.
  echo Python 找到了，但无法 import tkinter，窗口无法显示。
  pause
  exit /b 1
)

echo.
echo 正在打开窗口...
start "BTD6 Schier" "%PY_EXE%" %PY_ARGS% panel.py
if errorlevel 1 (
  echo 启动失败。
  pause
  exit /b 1
)

echo 已启动。窗口默认置顶；若仍看不到，请看任务栏。
timeout /t 3 >nul
exit /b 0
