@echo off
REM double click this to start the app, close the window to stop it
REM (needs the database set up first, see README)
cd /d "%~dp0"
title CourseGraph
echo Starting CourseGraph, the browser will open in a few seconds...
echo.
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
py apppp.py
echo.
echo App stopped. If it says the address is in use, it's already running in another window.
pause
