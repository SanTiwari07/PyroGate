param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}$')][string]$Name,
    [ValidateRange(1, 500)][int]$Epochs = 8,
    [ValidateRange(1, 32)][int]$Batch = 8,
    [ValidateRange(0, 1000000)][double]$GradientLimit = 0,
    [ValidateRange(1, 500)][int]$Patience = 8,
    [switch]$Resume
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root
$priorPythonPath = $env:PYTHONPATH
try {
    $mlPython = (Resolve-Path -LiteralPath '.venv-ml/Scripts/python.exe').Path
    $dataset = (Resolve-Path -LiteralPath '.tools/datasets/battery-v1').Path
    if (!(Test-Path -LiteralPath (Join-Path $dataset 'MANIFEST.json') -PathType Leaf)) {
        throw 'The prepared battery-v1 dataset needs MANIFEST.json.'
    }
    $yolox = (Resolve-Path -LiteralPath '.tools/yolox').Path
    $revision = git -C $yolox rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $revision -ne '6ddff4824372906469a7fae2dc3206c7aa4bbaee') {
        throw 'The local YOLOX checkout must match the revision in ml/README.md.'
    }
    $env:PYTHONPATH = $yolox
    $run = Join-Path (Resolve-Path -LiteralPath '.tools').Path $Name
    $checkpoint = Join-Path $run 'latest.pth'
    if ($Resume -and !(Test-Path -LiteralPath $checkpoint -PathType Leaf)) {
        throw "Resume checkpoint is missing at $checkpoint"
    }
    if (!$Resume -and (Test-Path -LiteralPath $run)) {
        throw "Experiment directory already exists at $run. Use -Resume or choose a new name."
    }
    New-Item -ItemType Directory -Path $run -Force | Out-Null
    $limit = $GradientLimit.ToString([System.Globalization.CultureInfo]::InvariantCulture)
    $trainingArgs = @('-u', 'ml/train_batteries.py', $dataset, $run,
                      '--epochs', $Epochs, '--batch', $Batch, '--gradient-limit', $limit, '--patience', $Patience)
    if ($Resume) { $trainingArgs += '--resume' }
    $log = Join-Path $run 'training.log'
    Write-Host "Training log at $log"
    & $mlPython @trainingArgs 2>&1 | Tee-Object -FilePath $log -Append
    if ($LASTEXITCODE -ne 0) { throw "Training exited with code $LASTEXITCODE. See $log." }
}
finally {
    $env:PYTHONPATH = $priorPythonPath
    Pop-Location
}
