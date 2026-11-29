$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "== 4-maktab platformasi: o'rnatish ==" -ForegroundColor Cyan

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Virtual muhit yaratilmoqda..."
    python -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Copy-Item .env.example .env
    Write-Host "`.env` yaratildi. SECRET_KEY ni almashtirishni unutmang." -ForegroundColor Yellow
}

if (Get-Command npm -ErrorAction SilentlyContinue) {
    npm install
    npm run css:build
    npm run vendor
} else {
    Write-Warning "npm topilmadi. Tailwind CSS va vendor fayllar yangilanmadi."
}

& .\.venv\Scripts\python.exe manage.py migrate
& .\.venv\Scripts\python.exe manage.py seed_authentic

Write-Host ""
Write-Host "Tayyor. Keyingi qadamlar:" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\python.exe manage.py createsuperuser"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\start.ps1"
