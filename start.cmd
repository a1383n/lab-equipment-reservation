@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto dependencies
py -3 -m venv .venv || python -m venv .venv || goto failed
:dependencies
".venv\Scripts\python.exe" -c "from src.app import create_app" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
".venv\Scripts\python.exe" -m src.launch
if errorlevel 1 goto failed
exit /b
:failed
echo Check Python installation, internet access and port 5000.
pause
exit /b 1
