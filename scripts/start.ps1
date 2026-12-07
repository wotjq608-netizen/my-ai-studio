$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Backend = Join-Path $Root "backend"
$PidFile = Join-Path $Root "logs\server.pid"

New-Item -ItemType Directory -Force -Path (Join-Path $Root "logs") | Out-Null

$proc = Start-Process -FilePath (Join-Path $Backend ".venv\Scripts\uvicorn.exe") `
    -ArgumentList "app.main:app --host 127.0.0.1 --port 8000" `
    -WorkingDirectory $Backend `
    -PassThru

$proc.Id | Out-File -FilePath $PidFile -Encoding ascii
Write-Host "MY AI STUDIO started (PID: $($proc.Id)) -> http://127.0.0.1:8000"
