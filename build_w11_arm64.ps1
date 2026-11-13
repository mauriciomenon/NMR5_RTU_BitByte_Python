param()

# Clean + test + build all PyInstaller distributables into dist\w11\arm64\.
$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "scripts\python\build_shortcut_w11.ps1") -Arch arm64
exit $LASTEXITCODE
