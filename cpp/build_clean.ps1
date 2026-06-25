param(
    [string]$BuildDir = "build",
    [string]$Generator = "Ninja",
    [string]$CmakeCmd = ""
)

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BuildPath = Join-Path $ScriptDir $BuildDir
$BuildPath = [System.IO.Path]::GetFullPath($BuildPath)
$OldBuildPath = "$BuildPath.previous.$PID"
$DeployPath = Join-Path $ScriptDir "deploy"
$BuildSucceeded = $false

$ProjectLog = Join-Path $BuildPath "runtime-check.log"
$VisualSmokeLog = Join-Path $BuildPath "visual-smoke.log"
$VisualSmokePng = Join-Path $BuildPath "visual-smoke.png"

Write-Output "Cleaning Windows C++ build artifacts in: $ScriptDir"

if (Test-Path $OldBuildPath) { Remove-Item -Recurse -Force $OldBuildPath }
if (Test-Path $BuildPath) { Move-Item -Force $BuildPath $OldBuildPath }
New-Item -ItemType Directory -Force -Path $BuildPath | Out-Null

if (-not [string]::IsNullOrWhiteSpace($CmakeCmd) -and (Test-Path $CmakeCmd)) {
    $CMakeExe = $CmakeCmd
} elseif ($env:CPP_CMAKE_CMD -and (Get-Command $env:CPP_CMAKE_CMD -ErrorAction SilentlyContinue)) {
    $CMakeExe = $env:CPP_CMAKE_CMD
} elseif ($env:NMR5_CMAKE_CMD -and (Get-Command $env:NMR5_CMAKE_CMD -ErrorAction SilentlyContinue)) {
    $CMakeExe = $env:NMR5_CMAKE_CMD
} elseif (Get-Command qt-cmake -ErrorAction SilentlyContinue) {
    $CMakeExe = "qt-cmake"
} elseif (Get-Command cmake -ErrorAction SilentlyContinue) {
    $CMakeExe = "cmake"
} else {
    throw "CMake executable not found. Set CPP_CMAKE_CMD or NMR5_CMAKE_CMD."
}

Write-Output "Configuring with $CMakeExe and generator $Generator"
try {
    & $CMakeExe -S $ScriptDir -B $BuildPath -G $Generator
    & $CMakeExe --build $BuildPath

    $BuildSucceeded = $true
    if (Test-Path $DeployPath) { Remove-Item -Recurse -Force $DeployPath }
    if (Test-Path $OldBuildPath) { Remove-Item -Recurse -Force $OldBuildPath }
    Remove-Item -ErrorAction SilentlyContinue -Force $ProjectLog, $VisualSmokeLog, $VisualSmokePng
} finally {
    if (-not $BuildSucceeded) {
        if (Test-Path $BuildPath) { Remove-Item -Recurse -Force $BuildPath }
        if (Test-Path $OldBuildPath) { Move-Item -Force $OldBuildPath $BuildPath }
    }
}

Write-Output "Build finished. Binaries in: $BuildPath"
