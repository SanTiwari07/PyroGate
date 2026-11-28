param(
    [ValidateRange(1, 65535)][int]$BackendPort = 8000,
    [ValidateRange(1, 65535)][int]$FrontendPort = 5173,
    [switch]$Offline,
    [ValidateNotNullOrEmpty()][string]$ModelDir,
    [switch]$FixtureOnly
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$root = $PSScriptRoot
$frontend = Join-Path $root 'frontend'
$venv = Join-Path $root '.venv'
$python = Join-Path $venv 'Scripts\python.exe'
$backendUrl = "http://127.0.0.1:$BackendPort"
$frontendUrl = "http://127.0.0.1:$FrontendPort"
$logDir = Join-Path $root ".tools\startup\$BackendPort-$FrontendPort"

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

if ($FixtureOnly -and $PSBoundParameters.ContainsKey('ModelDir')) {
    throw 'Choose either -FixtureOnly or -ModelDir.'
}
$configuredModel = if ($FixtureOnly) { $null } elseif ($PSBoundParameters.ContainsKey('ModelDir')) { $ModelDir } else { $env:PYROGATE_MODEL_DIR }
$frozenModel = -not $FixtureOnly -and -not $configuredModel
if ($frozenModel) {
    $knownExport = Join-Path $root '.tools\seven-class-run2-best-onnx'
    $configuredModel = if (Test-Path -LiteralPath $knownExport) { $knownExport } else { '.tools\models\pyrogate-seven-e3-7445578a' }
}
$modelPath = if ($configuredModel) {
    if (-not [IO.Path]::IsPathRooted($configuredModel)) { $configuredModel = Join-Path $root $configuredModel }
    [IO.Path]::GetFullPath($configuredModel)
}

$node = (Get-Command node.exe -ErrorAction Stop).Source
$npm = (Get-Command npm.cmd -ErrorAction Stop).Source
if ($BackendPort -eq $FrontendPort) { throw 'The backend and dashboard must use different ports.' }
foreach ($port in $BackendPort, $FrontendPort) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        $owner = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
        $service = 'a listening application'
        try {
            $spec = Invoke-RestMethod -Uri "http://127.0.0.1:$port/openapi.json" -TimeoutSec 2
            if ($spec.info.title -eq 'PyroGate') { $service = 'a PyroGate endpoint' }
        } catch {
            # A non-HTTP listener, or an application without an OpenAPI route.
        }
        throw "Port $port serves $service. Owner: $($owner.ProcessName) (PID $($listener.OwningProcess)). Stop your existing launcher with Ctrl+C, or choose free ports with .\start.ps1 -BackendPort 8180 -FrontendPort 5183."
    }
}

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    if ($Offline) { throw 'The local Python environment is missing. Run .\start.ps1 once with internet access to set it up.' }
    Write-Host 'Creating the Python virtual environment...'
    & python -m venv $venv
    Assert-NativeSuccess 'Virtual environment creation'
}

if ($Offline) {
    Write-Host 'Using local Python and frontend dependencies.'
} else {
    Write-Host 'Checking Python dependencies...'
    $requirements = Join-Path $root 'backend\requirements-dev.txt'
    & $python -m pip --disable-pip-version-check install --quiet -r $requirements
    Assert-NativeSuccess 'Python dependency installation'
}

$lockHash = (Get-FileHash -LiteralPath (Join-Path $frontend 'package-lock.json')).Hash
$lockStamp = Join-Path $frontend 'node_modules\.pyrogate-lock.sha256'
$vite = Join-Path $frontend 'node_modules\vite\bin\vite.js'
if (-not (Test-Path -LiteralPath $vite -PathType Leaf) -or
    -not (Test-Path -LiteralPath $lockStamp -PathType Leaf) -or
    (Get-Content -LiteralPath $lockStamp -Raw).Trim() -ne $lockHash) {
    if ($Offline) { throw 'Frontend dependencies need setup for this lockfile. Run .\start.ps1 once with internet access.' }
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
    $priorModel = $env:PYROGATE_MODEL_DIR
    $priorFrozenModel = $env:PYROGATE_FROZEN_MODEL
    try {
        $env:PYROGATE_MODEL_DIR = $modelPath
        $env:PYROGATE_FROZEN_MODEL = if ($frozenModel) { '1' }
        $backend = Start-Process -FilePath $python -ArgumentList @(
            '-m', 'uvicorn', 'app.main:app', '--app-dir', 'backend', '--host', '127.0.0.1', '--port', $BackendPort
        ) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDir 'api.log') -RedirectStandardError (Join-Path $logDir 'api-error.log')
    } finally {
        $env:PYROGATE_MODEL_DIR = $priorModel
        $env:PYROGATE_FROZEN_MODEL = $priorFrozenModel
    }
    Wait-ForServer $backend "$backendUrl/livez" 'FastAPI'
    Write-Host "Backend    $backendUrl (live, SQLite ready)"
    if ($modelPath) { Write-Host "Model dir  $modelPath" }
    try {
        $model = Invoke-RestMethod -Uri "$backendUrl/healthz" -TimeoutSec 3
        $modelReady = $model.onnx_ready
    } catch {
        if ([int]$_.Exception.Response.StatusCode -ne 503) { throw }
        # /livez returns the same model payload with HTTP 200 in this profile.
        $model = Invoke-RestMethod -Uri "$backendUrl/livez" -TimeoutSec 3
        $modelReady = $false
    }
    if ($modelReady) {
        Write-Host "Detector   $($model.model_version) (loaded, CPU inference ready)"
    } else {
        $reason = if ($model.model_status_reason) { $model.model_status_reason } else { 'Check the API error log.' }
        Write-Warning "Detector unavailable. $reason Fixture-only demonstrations and safe-hold uploads are available."
    }

    Write-Host 'Starting the dashboard...'
    $priorTarget = $env:PYROGATE_API_TARGET
    try {
        $env:PYROGATE_API_TARGET = $backendUrl
        $dashboard = Start-Process -FilePath $node -ArgumentList @('node_modules/vite/bin/vite.js', '--port', $FrontendPort) -WorkingDirectory $frontend -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDir 'dashboard.log') -RedirectStandardError (Join-Path $logDir 'dashboard-error.log')
    } finally {
        $env:PYROGATE_API_TARGET = $priorTarget
    }
    Wait-ForServer $dashboard "$frontendUrl/livez" 'Dashboard proxy'

    Write-Host "Dashboard  $frontendUrl (API proxy ready)"
    Write-Host 'Hardware   Virtual Hardware Lab available'
    try {
        $device = Invoke-RestMethod -Uri "$backendUrl/api/v1/device/status" -TimeoutSec 3
        $wokwi = switch ($device.connection) {
            'connected' { 'connected' }
            'disconnected' { 'enabled, waiting for authenticated ESP32 telemetry' }
            default { 'unavailable, configure device and operator tokens for connected mode' }
        }
        Write-Host "           Connected Wokwi $wokwi"
    } catch {
        Write-Warning 'Connected Wokwi status could not be read. See the API error log.'
    }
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
