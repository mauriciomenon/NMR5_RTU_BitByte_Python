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
$StageZipPath = Join-Path $StageRoot "package-$PID\nmr5-qml-$Version-w11-with-qt.zip"

try {
    if (Test-Path $StageInstallDir) {
        Remove-Item -Recurse -Force $StageInstallDir
    }
    New-Item -ItemType Directory -Force -Path $StageInstallDir | Out-Null

    cmake --install $BuildDir --prefix $StageInstallDir

    $ExePath = Join-Path $StageInstallDir "bin\nmr5_qml.exe"
    if (-not (Test-Path $ExePath)) {
        throw "Executable not found: $ExePath"
    }

    $WinDeployQt = $env:WINDEPLOYQT
    if (-not $WinDeployQt) {
        $Command = Get-Command windeployqt.exe -ErrorAction SilentlyContinue
        if ($Command) {
            $WinDeployQt = $Command.Source
        }
    }
    if ($WinDeployQt -and (Test-Path $WinDeployQt)) {
        $QmlDir = Join-Path $PSScriptRoot "..\qml"
        & $WinDeployQt --qmldir $QmlDir $ExePath
    }

    if (Test-Path $StageZipPath) {
        Remove-Item -Force $StageZipPath
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $StageZipPath -Parent) | Out-Null
    Compress-Archive -Path (Join-Path $StageInstallDir "*") -DestinationPath $StageZipPath

    $ZipPath = Join-Path $InstallParent "nmr5-qml-$Version-w11-with-qt.zip"
    if (Test-Path $InstallDir) {
        Remove-Item -Recurse -Force $InstallDir
    }
    if (Test-Path $ZipPath) {
        Remove-Item -Force $ZipPath
    }
    Move-Item -Force $StageInstallDir $InstallDir
    Move-Item -Force $StageZipPath $ZipPath
    Copy-Item -Force (Join-Path $InstallDir "bin\nmr5_qml.exe") (Join-Path $InstallParent "nmr5_qml.exe")

    Write-Output "Created $ZipPath"
} finally {
    if (Test-Path $StageRoot) {
        Remove-Item -Recurse -Force $StageRoot
    }
}
