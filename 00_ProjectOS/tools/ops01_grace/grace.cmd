@echo off
setlocal
"%~dp0..\..\Tulpa\runtime\python.exe" -B -X utf8 "%~dp0grace.py" %1
exit /b %errorlevel%
