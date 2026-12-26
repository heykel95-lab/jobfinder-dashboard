@echo off
rem Windows: double-click this file. Missing Python is downloaded into this folder (.tools), nothing is installed system-wide.
setlocal
cd /d "%~dp0"
if not exist jobfinder\server.py goto unpack
.venv\Scripts\python -c "import sys" >nul 2>nul && goto packages
echo First start: setting up JobFinder. This takes a minute or two...
if exist .venv rmdir /s /q .venv
if defined JOBFINDER_OWN_PYTHON goto own
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul && goto venv
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>nul && goto venv
:own
echo Getting Python for JobFinder...
set "UV_INSTALL_DIR=%~dp0.tools"
set "UV_PYTHON_INSTALL_DIR=%~dp0.tools\python"
set "UV_CACHE_DIR=%~dp0.tools\cache"
set "UV_NO_MODIFY_PATH=1"
if not exist .tools\uv.exe powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/0.14.0/install.ps1 | iex" >nul 2>nul
.tools\uv.exe venv -q --seed --managed-python --python 3.13 .venv || goto failed
goto shortcut
:venv
%PY% -m venv .venv || goto own
:shortcut
if "%~1"=="" powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\JobFinder.lnk'); $s.TargetPath=(Resolve-Path 'start.bat').Path; $s.WorkingDirectory=(Get-Location).Path; $s.IconLocation=(Resolve-Path 'jobfinder\web\icon.ico').Path; $s.Save()" >nul 2>nul && echo A JobFinder icon is now on your desktop.
:packages
fc /b requirements.txt .venv\installed.txt >nul 2>nul && goto run
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || goto failed
copy /y requirements.txt .venv\installed.txt >nul
:run
.venv\Scripts\python -m jobfinder %*
if errorlevel 1 pause
exit /b
:unpack
echo Please unpack the ZIP first: right-click it, choose "Extract all", then start this file in the new folder.
pause
exit /b 1
:failed
echo The setup did not finish. Check your internet connection and start again.
echo If it still fails, install Python yourself: https://www.python.org/downloads/
pause
exit /b 1
