param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
& (Join-Path $RootDir "scripts\python\build_python_nuitka_w11.ps1")

$Arch = $env:PROCESSOR_ARCHITECTURE
if ($Arch -eq "AMD64") {
    $Arch = "amd64"
} elseif ($Arch -eq "ARM64") {
    $Arch = "arm64"
} else {
    $Arch = $Arch.ToLowerInvariant()
}

& (Join-Path $RootDir "dist\w11\$Arch\nuitka\nmr5-rtu-bitbyte-python-nuitka_runtime\nmr5-rtu-bitbyte-python-nuitka.exe")
