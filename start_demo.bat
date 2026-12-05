@echo off
REM Double-click to start the CourseGraph demo. Close this window to stop it.
cd /d "%~dp0"
title CourseGraph demo (close this window to stop)
echo Starting CourseGraph... your browser will open in a few seconds.
echo PostgreSQL runs on its own in the background; nothing else to open.
echo.
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
"C:\Users\musit\AppData\Local\Python\pythoncore-3.14-64\python.exe" app\app.py
echo.
echo The app stopped. If it says the address is already in use, the demo is already running
echo in another window: just open http://127.0.0.1:5000 in your browser.
pause
