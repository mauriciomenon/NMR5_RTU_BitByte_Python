param()

$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot
& (Join-Path $RootDir "scripts\python\build_run_python_nuitka_w11.ps1")
