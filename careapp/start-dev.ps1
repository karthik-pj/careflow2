param(
    [switch]$SkipMigrations
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$frontendDir = Join-Path $root "frontend"
$backendDir = Join-Path $root "backend"

if (-not (Test-Path $venvPython)) {
    throw "careapp root virtualenv not found at $venvPython"
}

if (-not (Test-Path (Join-Path $frontendDir "package.json"))) {
    throw "frontend/package.json not found"
}

$migrationCommand = if ($SkipMigrations) {
    "Write-Host 'Skipping migrations';"
} else {
    "& '$venvPython' -m alembic upgrade head;"
}

$backendCommand = @"
Set-Location '$root'
$migrationCommand
Set-Location '$backendDir'
& '$venvPython' run.py
"@

$frontendCommand = @"
Set-Location '$frontendDir'
npm run dev
"@

$caresetCommand = @"
Set-Location '$root\..\CareSet_new'
uv run streamlit run app.py
"@

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    $backendCommand
)

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    $frontendCommand
)

Start-Process powershell -ArgumentList @(
    "-NoExit",
    "-Command",
    $caresetCommand
)

Write-Host "Started CareApp dev windows."
Write-Host "Frontend: http://localhost:5173"
Write-Host "Backend: uses PORT from careapp/.env"

