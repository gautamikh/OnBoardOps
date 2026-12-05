$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not (Test-Path .env)) {
    throw 'Create .env from .env.example and set POSTGRES_PASSWORD first.'
}
docker compose build api web
if ($LASTEXITCODE -ne 0) { throw 'Image build failed.' }
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Services failed to start.' }
docker compose exec ollama ollama pull qwen2.5:3b
if ($LASTEXITCODE -ne 0) { throw 'Chat model download failed.' }
docker compose exec ollama ollama pull nomic-embed-text:v1.5
if ($LASTEXITCODE -ne 0) { throw 'Embedding model download failed.' }
Write-Host 'Open http://localhost:8080 and click Index demo policies.'
