$ErrorActionPreference = 'Stop'

& python -m compileall -q $PSScriptRoot
if ($LASTEXITCODE) { exit $LASTEXITCODE }
foreach ($file in Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'web') -Filter '*.js') {
    & node --check $file.FullName
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& python -m unittest discover -s (Join-Path $PSScriptRoot 'tests') -v
exit $LASTEXITCODE
