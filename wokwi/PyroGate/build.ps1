param([switch]$Connected)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$sketch = Join-Path $project 'sketch'
$buildName = 'build'
$options = @()
if ($Connected) {
    if (-not (Test-Path (Join-Path $sketch 'connected_secrets.h'))) {
        throw 'Populate sketch/connected_secrets.h from connected_secrets.example.h first.'
    }
    $buildName = 'build-connected'
    $options = @('--build-property', 'compiler.cpp.extra_flags=-DPYROGATE_CONNECTED')
}
$build = Join-Path $project $buildName
arduino-cli compile --fqbn esp32:esp32:esp32 --warnings all --output-dir $build @options $sketch
if ($LASTEXITCODE) { exit $LASTEXITCODE }
