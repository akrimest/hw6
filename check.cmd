@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
where java >nul 2>nul
if errorlevel 1 (
    for /d %%D in ("%USERPROFILE%\.jdks\openjdk-*") do if exist "%%D\bin\java.exe" set "PATH=%%D\bin;%PATH%"
)
where java >nul 2>nul || (echo JDK 17+ required & exit /b 1)
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || exit /b 1
)
set "PATH=%CD%\.venv\Scripts;%PATH%"
python -m pip install --disable-pip-version-check --retries 2 -r requirements-dev.txt || exit /b 1
if /i "%~1"=="format" (
    black src tests || exit /b 1
)
python checks.py
exit /b %errorlevel%
