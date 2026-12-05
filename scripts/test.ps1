$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
docker build -t onboardops-api:dev ./backend
if ($LASTEXITCODE -ne 0) { throw 'Backend build failed.' }
docker build -f backend/Dockerfile.test -t onboardops-tests:dev ./backend
if ($LASTEXITCODE -ne 0) { throw 'Test image build failed.' }
try {
    docker compose -p onboardops-integration -f compose.test.yaml up --abort-on-container-exit --exit-code-from tests
    if ($LASTEXITCODE -ne 0) { throw 'Backend tests failed.' }
} finally {
    docker compose -p onboardops-integration -f compose.test.yaml down
}
docker build -t onboardops-web:test ./frontend
if ($LASTEXITCODE -ne 0) { throw 'Frontend build or lint failed.' }
Write-Host 'Backend integration tests, frontend build, and lint passed.'
