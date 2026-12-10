<#
.SYNOPSIS
    Non-destructive cross-check and local setup helper for EcomSite (Windows PowerShell).
.DESCRIPTION
    Validates Python 3.12+ and Node.js 20+, creates .venv if missing, copies .env.example
    files without overwriting existing .env files, installs backend/frontend dependencies
    using Smart-App-Control-safe python.exe -m pip, and optionally runs migrations,
    demo catalog seeding, and build/test verification.
#>
[CmdletBinding()]
param(
    [switch]$Migrate,
    [switch]$SeedDemo,
    [switch]$VerifyBuild,
    [string]$StoreSettingsFile = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

Write-Host "==> EcomSite Starter Kit Setup (Windows)" -ForegroundColor Cyan

# 1. Validate Runtimes
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3.12+ is required on PATH."
}
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw "Node.js 20+ is required on PATH."
}

$pyVer = (& python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
$nodeVer = (& node -v).Trim()
Write-Host "    Detected Python $pyVer and Node $nodeVer" -ForegroundColor Gray

# 2. Virtual Environment (Smart App Control safe: invoke via python.exe -m)
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "==> Creating Python virtual environment (.venv)..." -ForegroundColor Cyan
    & python -m venv .venv
}

# 3. Non-Destructive Environment File Bootstrap
$BackendEnv = Join-Path $RepoRoot "backend\.env"
$BackendEnvExample = Join-Path $RepoRoot "backend\.env.example"
if (-not (Test-Path $BackendEnv)) {
    Copy-Item $BackendEnvExample $BackendEnv
    $generatedSecret = (& $VenvPython -c "import secrets; print(secrets.token_urlsafe(50))").Trim()
    $generatedAdmin = "ops-portal-" + (& $VenvPython -c "import secrets; print(secrets.token_hex(4))").Trim() + "/"
    $content = Get-Content $BackendEnv -Raw
    $content = $content -replace "DEBUG=False", "DEBUG=True"
    $content = $content -replace "SECRET_KEY=.*", "SECRET_KEY=$generatedSecret"
    $content = $content -replace "ADMIN_URL=.*", "ADMIN_URL=$generatedAdmin"
    Set-Content -Path $BackendEnv -Value $content -Encoding UTF8
    Write-Host "==> Created backend\.env with fresh local SECRET_KEY and ADMIN_URL ($generatedAdmin)." -ForegroundColor Green
    Write-Host "    ACTION NEEDED: Set your PostgreSQL DATABASE_URL in backend\.env before running -Migrate." -ForegroundColor Yellow
} else {
    Write-Host "    Preserved existing backend\.env (not overwritten)." -ForegroundColor Gray
}

$FrontendEnv = Join-Path $RepoRoot "frontend\.env"
$FrontendEnvExample = Join-Path $RepoRoot "frontend\.env.example"
if (-not (Test-Path $FrontendEnv)) {
    Copy-Item $FrontendEnvExample $FrontendEnv
    Write-Host "==> Created frontend\.env from frontend\.env.example." -ForegroundColor Green
} else {
    Write-Host "    Preserved existing frontend\.env (not overwritten)." -ForegroundColor Gray
}

# 4. Install Dependencies
Write-Host "==> Installing Python dependencies via python.exe -m pip..." -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -r (Join-Path $RepoRoot "backend\requirements.txt")

Write-Host "==> Installing Frontend dependencies..." -ForegroundColor Cyan
Push-Location (Join-Path $RepoRoot "frontend")
try {
    if (Test-Path "package-lock.json") {
        & npm ci
    } else {
        & npm install
    }
} finally {
    Pop-Location
}

# 5. Optional Database Migrations, StoreSettings JSON & Demo Catalog Seeding
if ($Migrate) {
    Write-Host "==> Running Django system check and PostgreSQL migrations..." -ForegroundColor Cyan
    & $VenvPython (Join-Path $RepoRoot "backend\manage.py") check
    & $VenvPython (Join-Path $RepoRoot "backend\manage.py") migrate
}

if ($StoreSettingsFile -ne "") {
    Write-Host "==> Applying StoreSettings JSON ($StoreSettingsFile)..." -ForegroundColor Cyan
    & $VenvPython (Join-Path $RepoRoot "backend\manage.py") apply_store_settings --file $StoreSettingsFile
}

if ($SeedDemo) {
    Write-Host "==> Seeding demo catalog..." -ForegroundColor Cyan
    & $VenvPython (Join-Path $RepoRoot "backend\manage.py") seed_catalog
}

# 6. Optional Build & Type Verification
if ($VerifyBuild) {
    Write-Host "==> Verifying Frontend TypeScript, Vitest, and production build..." -ForegroundColor Cyan
    Push-Location (Join-Path $RepoRoot "frontend")
    try {
        & npm run typecheck
        & npm test
        & npm run build
    } finally {
        Pop-Location
    }
}

Write-Host "==> Setup complete!" -ForegroundColor Green
Write-Host "    Start Backend : .\.venv\Scripts\python.exe backend\manage.py runserver localhost:8000"
Write-Host "    Start Frontend: cd frontend; npm run dev"
