# Launch Smart Campus Connect (Backend + Frontend) in separate PowerShell windows
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\.venv\Scripts\python.exe run.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm.cmd run dev"

Write-Host "Starting FastAPI backend at http://127.0.0.1:8000 and React frontend at http://localhost:5173"
