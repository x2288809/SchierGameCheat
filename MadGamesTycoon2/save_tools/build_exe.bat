@echo off
chcp 65001 >nul
cd /d "%~dp0"

python -m pip install -U pyinstaller -i https://pypi.tuna.tsinghua.edu.cn/simple
if errorlevel 1 (
  echo pip / PyInstaller 安装失败
  pause
  exit /b 1
)

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name "MGT2存档修改器" ^
  --hidden-import mgt2_save ^
  editor.py

if errorlevel 1 (
  echo 打包失败
  pause
  exit /b 1
)

echo.
echo 完成: dist\MGT2存档修改器.exe
echo 可直接把这一个 exe 发给别人使用。
pause
