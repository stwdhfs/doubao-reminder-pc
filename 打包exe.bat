@echo off
setlocal
cd /d "%~dp0"
echo ============================================
echo   定时提醒 - 打包成 exe
echo ============================================
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo [X] 没找到 Python。
  echo     去 python.org 下载安装，第一屏务必勾选 "Add Python to PATH"，
  echo     装完关掉本窗口重新双击一次。
  echo.
  pause
  exit /b
)
echo [1/3] 安装 PyInstaller ...
python -m pip install --upgrade pip >nul 2>nul
python -m pip install --upgrade pyinstaller
if errorlevel 1 (
  echo.
  echo [X] PyInstaller 安装失败，检查网络后重试。
  pause
  exit /b
)
echo.
echo [2/3] 开始打包，等 1-2 分钟 ...
python -m PyInstaller --noconfirm --onefile --windowed --name "定时提醒" reminder_pc.py
if errorlevel 1 (
  echo.
  echo [X] 打包失败，把上面的红字发出来。
  pause
  exit /b
)
echo.
echo [3/3] 完成！exe 在： %cd%\dist\定时提醒.exe
echo     这个 exe 可以单独拷走，别的 Windows 电脑双击就能用。
echo.
pause
