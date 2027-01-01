@echo off
rem Author: Matous Tuma
rem Starts the program. Uses the "py" launcher if it exists (python.org install),
rem otherwise "python".
cd /d "%~dp0.."
where py >nul 2>nul
if %errorlevel%==0 (py -3 src\app.py) else (python src\app.py)
if errorlevel 1 pause
