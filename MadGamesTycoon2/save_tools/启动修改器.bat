@echo off
chcp 65001 >nul
cd /d "%~dp0"
python editor.py
if errorlevel 1 (
  echo.
  echo 启动失败：请确认已安装 Python 3，并且可在命令行运行 python。
  pause
)
