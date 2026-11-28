$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$build = Join-Path $project 'build'
$staging = Join-Path $build 'sketch'
New-Item -ItemType Directory -Path $staging -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $project 'sketch.ino'), (Join-Path $project 'pyrogate_policy.h') -Destination $staging -Force
arduino-cli compile --fqbn esp32:esp32:esp32 --warnings all --output-dir $build $staging
if ($LASTEXITCODE) { exit $LASTEXITCODE }
