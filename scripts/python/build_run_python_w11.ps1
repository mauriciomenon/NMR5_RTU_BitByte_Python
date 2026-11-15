param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
& (Join-Path $RootDir "scripts\python\build_python_w11.ps1")

$Arch = $env:PROCESSOR_ARCHITECTURE
if ($Arch -eq "AMD64") {
    $Arch = "amd64"
} elseif ($Arch -eq "ARM64") {
    $Arch = "arm64"
} else {
    $Arch = $Arch.ToLowerInvariant()
}

$Exe = Get-ChildItem -Path (Join-Path $RootDir "dist\w11\$Arch") -Filter "nmr5-rtu-bitbyte-python-*-w11-$Arch.exe" | Select-Object -First 1
if (-not $Exe) { throw "Executable not found in dist\w11\$Arch" }
& $Exe.FullName
