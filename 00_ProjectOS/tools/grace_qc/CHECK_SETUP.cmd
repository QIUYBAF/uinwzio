@echo off
setlocal
pushd "%~dp0"
where py.exe >nul 2>nul
if errorlevel 1 goto python
py -3 -X utf8 grace_qc.py --doctor
goto finish
:python
python -X utf8 grace_qc.py --doctor
:finish
pause
popd
endlocal
