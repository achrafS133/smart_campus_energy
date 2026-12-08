@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  echo Run scripts\setup.ps1 first
  exit /b 1
)
echo Starting PFE Brain: http://localhost:8091/
".venv\Scripts\python.exe" -m uvicorn pfe_brain.api.main:create_app --factory --host 0.0.0.0 --port 8091
