$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$root = $PSScriptRoot
$frontend = Join-Path $root 'frontend'
$venv = Join-Path $root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
$backendUrl = 'http://127.0.0.1:8000'
$frontendUrl = 'http://127.0.0.1:5173'
$logDir = Join-Path $root '.tools\startup'

function Assert-NativeSuccess($step) {
    if ($LASTEXITCODE -ne 0) { throw "$step failed (exit code $LASTEXITCODE)." }
}

function Wait-ForServer($server, $url, $name) {
    $deadline = [DateTime]::UtcNow.AddSeconds(30)
    do {
        if ($server.HasExited) { throw "$name exited during startup. See $logDir." }
        try {
            $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) { return }
        } catch {
            Start-Sleep -Milliseconds 250
        }
    } while ([DateTime]::UtcNow -lt $deadline)
    throw "$name did not become ready at $url. See $logDir."
}

$node = (Get-Command node.exe -ErrorAction Stop).Source
$npm = (Get-Command npm.cmd -ErrorAction Stop).Source
foreach ($port in 8000, 5173) {
    if (Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue) {
        throw "Port $port is in use. Stop the existing server or application before running start.ps1."
    }
}

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    Write-Host 'Creating the Python virtual environment...'
    & python -m venv $venv
    Assert-NativeSuccess 'Virtual environment creation'
}

Write-Host 'Checking Python dependencies...'
$requirements = Join-Path $root 'backend\requirements-dev.txt'
& $python -m pip --disable-pip-version-check install --quiet -r $requirements
Assert-NativeSuccess 'Python dependency installation'

$lockHash = (Get-FileHash -LiteralPath (Join-Path $frontend 'package-lock.json')).Hash
$lockStamp = Join-Path $frontend 'node_modules\.pyrogate-lock.sha256'
$vite = Join-Path $frontend 'node_modules\vite\bin\vite.js'
if (-not (Test-Path -LiteralPath $vite -PathType Leaf) -or
    -not (Test-Path -LiteralPath $lockStamp -PathType Leaf) -or
    (Get-Content -LiteralPath $lockStamp -Raw).Trim() -ne $lockHash) {
    Write-Host 'Installing frontend dependencies...'
    & $npm --prefix $frontend ci --no-audit --no-fund
    Assert-NativeSuccess 'Frontend dependency installation'
    Set-Content -LiteralPath $lockStamp -Value $lockHash -Encoding Ascii
}

New-Item -ItemType Directory -Force -Path $logDir | Out-Null

$backend = $null
$dashboard = $null
try {
    Write-Host 'Starting FastAPI...'
    $backend = Start-Process -FilePath $python -ArgumentList @(
        '-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', '8000'
    ) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDir 'api.log') -RedirectStandardError (Join-Path $logDir 'api-error.log')
    Wait-ForServer $backend "$backendUrl/livez" 'FastAPI'

    Write-Host 'Starting the dashboard...'
    $priorTarget = $env:PYROGATE_API_TARGET
    try {
        $env:PYROGATE_API_TARGET = $backendUrl
        $dashboard = Start-Process -FilePath $node -ArgumentList 'node_modules/vite/bin/vite.js' -WorkingDirectory $frontend -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDir 'dashboard.log') -RedirectStandardError (Join-Path $logDir 'dashboard-error.log')
    } finally {
        $env:PYROGATE_API_TARGET = $priorTarget
    }
    Wait-ForServer $dashboard "$frontendUrl/livez" 'Dashboard proxy'

    Write-Host "Dashboard  $frontendUrl"
    Write-Host "API docs   $backendUrl/docs"
    Write-Host "Logs       $logDir"
    Write-Host 'Press Ctrl+C to stop both servers.'
    while (-not $backend.HasExited -and -not $dashboard.HasExited) {
        Start-Sleep -Milliseconds 500
    }
    throw "A server exited. See $logDir."
} finally {
    foreach ($server in @($dashboard, $backend)) {
        if ($null -ne $server -and -not $server.HasExited) {
            & taskkill.exe /PID $server.Id /T /F 2>$null | Out-Null
        }
    }
}
