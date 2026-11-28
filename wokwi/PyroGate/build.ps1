$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$build = Join-Path $project 'build'
$sketch = Join-Path $project 'sketch'
arduino-cli compile --fqbn esp32:esp32:esp32 --warnings all --output-dir $build $sketch
if ($LASTEXITCODE) { exit $LASTEXITCODE }
