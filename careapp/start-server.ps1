param(
    [switch]$BuildFrontend
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$frontendDir = Join-Path $root "frontend"
$backendDir = Join-Path $root "backend"
$frontendDist = Join-Path $frontendDir "dist"

if (-not (Test-Path $venvPython)) {
    throw "careapp root virtualenv not found at $venvPython"
}

if ($BuildFrontend -or -not (Test-Path $frontendDist)) {
    Push-Location $frontendDir
    try {
        npm run build
    } finally {
        Pop-Location
    }
}

Push-Location $root
try {
    & $venvPython -m alembic upgrade head
} finally {
    Pop-Location
}

Push-Location $backendDir
try {
    & $venvPython run.py
} finally {
    Pop-Location
}

