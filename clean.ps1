# "make clean": removes build intermediates and test caches. -Dist also removes the products in dist\.
# .venv\ and .tools\ (pinned uv, CPython and NSIS downloads) are kept; delete them by hand to start over.
param([switch]$Dist)
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Targets = @("build", "dist\.stage", ".pytest_cache", ".ruff_cache", "__pycache__", "tests\__pycache__" | ForEach-Object { Join-Path $Root $_ })
$Targets += Get-ChildItem -Directory -Path $Root -Filter "build.stage.*" | ForEach-Object FullName
if (Test-Path (Join-Path $Root "dist")) {
    # Leftover of an interrupted publish step: dist\<os>\<arch>.previous.<pid>
    $Targets += Get-ChildItem -Directory -Path (Join-Path $Root "dist") | Get-ChildItem -Directory -Filter "*.previous.*" | ForEach-Object FullName
}
if ($Dist) { $Targets += Join-Path $Root "dist" }
foreach ($Target in $Targets) {
    if (Test-Path -LiteralPath $Target) {
        Remove-Item -Recurse -Force -LiteralPath $Target
        Write-Output "removed $Target"
    }
}
