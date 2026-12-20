@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
set "DIR=%~dp0"
set "HTML="
for %%f in ("%DIR%定时提醒.html" "%DIR%index.html") do (
  if exist %%~f if not defined HTML set "HTML=%%~f"
)
if not defined HTML (
  echo 找不到 定时提醒.html ，请把 html 文件和本 bat 放在同一个文件夹里。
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
) else (
  start "" "!HTML!"
)
