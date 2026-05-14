$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$alembic = Join-Path $root ".venv\Scripts\alembic.exe"
$uvicorn = Join-Path $root ".venv\Scripts\uvicorn.exe"
$backend = Join-Path $root "backend"
$alembicIni = Join-Path $root "alembic.ini"
$envFile = Join-Path $root ".env"
$port = "8000"

if (-not (Test-Path $python)) {
  throw "Python venv not found at $python"
}

if (-not (Test-Path $alembic)) {
  throw "Alembic executable not found at $alembic"
}

if (-not (Test-Path $uvicorn)) {
  throw "Uvicorn executable not found at $uvicorn"
}

if (Test-Path $envFile) {
  $portLine = Get-Content $envFile | Where-Object { $_ -match '^\s*PORT\s*=' } | Select-Object -First 1
  if ($portLine) {
    $port = ($portLine -split '=', 2)[1].Trim()
  }
}

Push-Location $root
try {
  & $alembic -c $alembicIni upgrade head
  if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
  }
} finally {
  Pop-Location
}

Push-Location $backend
try {
  & $uvicorn "app.main:app" --host "0.0.0.0" --port $port --reload
  exit $LASTEXITCODE
} finally {
  Pop-Location
}
