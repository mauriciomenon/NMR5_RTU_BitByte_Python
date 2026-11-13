param()

# Clean + test + build all PyInstaller distributables into dist\w11\amd64\.
$ErrorActionPreference = "Stop"
& (Join-Path $PSScriptRoot "scripts\python\build_shortcut_w11.ps1") -Arch amd64
exit $LASTEXITCODE
