param(
    [int]$Port = 8765,
    [string]$Data,
    [string]$Metrics,
    [string]$Docs
)
$ErrorActionPreference = 'Stop'
$runArgs = @((Join-Path $PSScriptRoot 'main.py'), '--port', $Port)
if ($Data) { $runArgs += @('--data', $Data) }
if ($Metrics) { $runArgs += @('--metrics', $Metrics) }
if ($Docs) { $runArgs += @('--docs', $Docs) }

& python @runArgs
exit $LASTEXITCODE

