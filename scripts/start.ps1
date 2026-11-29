$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    throw "Virtual muhit topilmadi. Avval scripts\setup.ps1 ni ishga tushiring."
}

Write-Host "Server: http://127.0.0.1:8000/" -ForegroundColor Green
& .\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
