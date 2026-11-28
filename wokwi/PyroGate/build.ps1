$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$build = Join-Path $project 'build'
$staging = Join-Path $build 'sketch'
$sketch = Join-Path $project 'sketch.ino'
if (-not (Test-Path -LiteralPath $sketch -PathType Leaf)) {
    $sketch = Join-Path $project 'sketch\sketch.ino'
}
New-Item -ItemType Directory -Path $staging -Force | Out-Null
Copy-Item -LiteralPath $sketch, (Join-Path $project 'pyrogate_policy.h') -Destination $staging -Force
arduino-cli compile --fqbn esp32:esp32:esp32 --warnings all --output-dir $build $staging
if ($LASTEXITCODE) { exit $LASTEXITCODE }
