param(
    [Parameter(Mandatory = $true)]
    [string]$BuildDir,

    [Parameter(Mandatory = $true)]
    [string]$InstallDir,

    [Parameter(Mandatory = $true)]
    [string]$Version
)

$ErrorActionPreference = "Stop"

$InstallParent = Split-Path $InstallDir -Parent
$StageRoot = Join-Path $InstallParent ".stage"
$StageInstallDir = Join-Path $StageRoot "package-$PID\nmr5_qml"
$StageZipPath = Join-Path $StageRoot "package-$PID\nmr5-qml-$Version-windows-with-qt.zip"

try {
    if (Test-Path $StageInstallDir) {
        Remove-Item -Recurse -Force $StageInstallDir
    }
    New-Item -ItemType Directory -Force -Path $StageInstallDir | Out-Null

    cmake --install $BuildDir --prefix $StageInstallDir

    $exePath = Join-Path $StageInstallDir "bin\nmr5_qml.exe"
    if (-not (Test-Path $exePath)) {
        throw "Executable not found: $exePath"
    }

    $windeployqt = $env:WINDEPLOYQT
    if (-not $windeployqt) {
        $command = Get-Command windeployqt.exe -ErrorAction SilentlyContinue
        if ($command) {
            $windeployqt = $command.Source
        }
    }
    if (-not $windeployqt -or -not (Test-Path $windeployqt)) {
        throw "windeployqt.exe not found. Install Qt tools or set WINDEPLOYQT."
    }

    $qmlDir = Join-Path $PSScriptRoot "..\qml"
    & $windeployqt --qmldir $qmlDir $exePath

    if (Test-Path $StageZipPath) {
        Remove-Item -Force $StageZipPath
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $StageZipPath -Parent) | Out-Null
    Compress-Archive -Path (Join-Path $StageInstallDir "*") -DestinationPath $StageZipPath

    $zipPath = Join-Path $InstallParent "nmr5-qml-$Version-windows-with-qt.zip"
    if (Test-Path $InstallDir) {
        Remove-Item -Recurse -Force $InstallDir
    }
    if (Test-Path $zipPath) {
        Remove-Item -Force $zipPath
    }
    Move-Item -Force $StageInstallDir $InstallDir
    Move-Item -Force $StageZipPath $zipPath

    Write-Output "Created $zipPath"
} finally {
    if (Test-Path $StageRoot) {
        Remove-Item -Recurse -Force $StageRoot
    }
}
