@echo off
chcp 65001 >nul
setlocal
echo ============================================
echo   定时提醒 - 打包成 exe
echo ============================================
where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo [X] 没找到 Python。
  echo     请先去 https://www.python.org/downloads/ 下载安装，
  echo     安装第一屏一定要勾选 "Add Python to PATH"，
  echo     装完关掉这个窗口重新双击一次。
  echo.
  pause
  exit /b
)
echo [1/3] 检查并安装 PyInstaller ...
python -m pip install --upgrade pip >nul 2>nul
python -m pip install --upgrade pyinstaller
if errorlevel 1 (
  echo.
  echo [X] PyInstaller 安装失败，检查网络后重试。
  pause
  exit /b
)
echo.
echo [2/3] 开始打包（大约 1-2 分钟）...
python -m PyInstaller --noconfirm --onefile --windowed --name "定时提醒" reminder_pc.py
if errorlevel 1 (
  echo.
  echo [X] 打包失败，把上面的红字发给我。
  pause
  exit /b
)
echo.
echo [3/3] 完成！
echo     exe 在这里： %cd%\dist\定时提醒.exe
echo     这个 exe 可以单独拷到任何 Windows 电脑直接双击运行，不用装 Python。
echo.
pause
