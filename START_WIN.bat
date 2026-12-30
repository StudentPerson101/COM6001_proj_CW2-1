@echo off
setlocal
cd /d "%~dp0" || goto failed
set PYTHONDONTWRITEBYTECODE=1
if exist .venv\Scripts\python.exe goto launch
call :findpython
if defined PY goto setup
where winget >nul 2>&1 || goto manual
choice /M "Python 3.13 is required. Install it via Windows Package Manager"
if errorlevel 2 goto manual
winget install --id Python.Python.3.13 --exact --source winget
call :findpython
if not defined PY goto manual
:setup
%PY% -m venv .venv || goto failed
:launch
.venv\Scripts\python.exe -B launch.py
if errorlevel 1 goto failed
exit /b 0
:findpython
set "PY="
py -3.13 -c "import sys;assert sys.version_info[:2]==(3,13)" >nul 2>&1 && set "PY=py -3.13"
if defined PY exit /b
python -c "import sys;assert sys.version_info[:2]==(3,13)" >nul 2>&1 && set "PY=python"
if defined PY exit /b
if exist "%LocalAppData%\Programs\Python\Python313\python.exe" set PY="%LocalAppData%\Programs\Python\Python313\python.exe"
exit /b
:manual
echo Install Python 3.13 x64 from https://www.python.org/downloads/windows/ and reopen this file.
pause
exit /b 1
:failed
echo Check write permissions, network during setup, and the user guide. Keep data intact.
pause
exit /b 1
