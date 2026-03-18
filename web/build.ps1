# Prepare backend build context
$ErrorActionPreference = "Stop"

Write-Host "Preparing backend build context..." -ForegroundColor Cyan

# Create backend_build directory
$buildDir = "backend_build"
if (Test-Path $buildDir) { Remove-Item -Recurse -Force $buildDir }
New-Item -ItemType Directory -Path $buildDir | Out-Null

# Copy backend files
Copy-Item "backend/Dockerfile" "$buildDir/Dockerfile"
Copy-Item "backend/main.py" "$buildDir/main.py"

# Copy shared src from desktop app
Copy-Item -Recurse "../excel_merger_pro/src" "$buildDir/src"

Write-Host "Build context ready." -ForegroundColor Green

# Build and run
docker compose up --build @args
