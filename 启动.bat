@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem 本脚本不依赖任何中文文件名，自动找同目录下的 html
set "HTML="
for %%f in ("*.html") do (
  if not defined HTML set "HTML=%%~ff"
)
if not defined HTML (
  echo.
  echo [!] 没找到 html 文件。
  echo     请把 启动.bat 和 reminder.html 放在同一个文件夹里再双击。
  echo.
  pause
  exit /b
)

set "FURL=file:///!HTML:\=/!"

set "BROWSER="
for %%p in (
  "%ProgramFiles%\Google\Chrome\Application\chrome.exe"
  "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
  "%LocalAppData%\Google\Chrome\Application\chrome.exe"
  "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe"
  "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"
) do (
  if exist %%p if not defined BROWSER set "BROWSER=%%~p"
)

if defined BROWSER (
  start "" "!BROWSER!" --app="!FURL!" --window-size=980,940
  exit /b
)

rem 没有 Chrome / Edge，就用系统默认方式打开
start "" "!HTML!"
