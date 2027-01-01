@echo off
rem Author: Matous Tuma
cd /d "%~dp0.."
where py >nul 2>nul
if %errorlevel%==0 (py -3 -m unittest discover -s test -v) else (python -m unittest discover -s test -v)
pause
