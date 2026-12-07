$Root = Split-Path -Parent $PSScriptRoot
$PidFile = Join-Path $Root "logs\server.pid"

if (Test-Path $PidFile) {
    $pidVal = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($pidVal) {
        Stop-Process -Id ([int]$pidVal) -Force -ErrorAction SilentlyContinue
        Write-Host "Stopped MY AI STUDIO process (PID: $pidVal)"
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
} else {
    Write-Host "No running MY AI STUDIO PID file found."
}
