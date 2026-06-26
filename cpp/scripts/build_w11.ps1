param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent $PSScriptRoot
$Version = (Get-Content -Raw (Join-Path $RootDir "scripts\VERSION")).Trim()
$BuildDir = Join-Path $RootDir "build"
$StageBuildDir = Join-Path $RootDir "build.stage.$PID"
$Arch = $env:PROCESSOR_ARCHITECTURE
if ($Arch -eq "AMD64") {
    $Arch = "amd64"
} elseif ($Arch -eq "ARM64") {
    $Arch = "arm64"
} else {
    $Arch = $Arch.ToLowerInvariant()
}
$DistDir = Join-Path $RootDir "dist\w11\$Arch"
$StageParent = Join-Path $RootDir "dist\.stage"
$StageDistDir = Join-Path $StageParent "w11-$Arch-$PID"
$OldDistDir = "$DistDir.previous.$PID"
$InstallDir = Join-Path $StageDistDir "nmr5_rtu"

function Invoke-StageCleanup {
    if (Test-Path $StageBuildDir) {
        Remove-Item -Recurse -Force $StageBuildDir
    }
    if (Test-Path $StageDistDir) {
        Remove-Item -Recurse -Force $StageDistDir
    }
    if (Test-Path $StageParent) {
        Remove-Item -Force $StageParent -ErrorAction SilentlyContinue
    }
}

function Publish-Dist {
    if (Test-Path $OldDistDir) {
        Remove-Item -Recurse -Force $OldDistDir
    }
    if (Test-Path $DistDir) {
        Move-Item -Force $DistDir $OldDistDir
    }
    New-Item -ItemType Directory -Force -Path (Split-Path $DistDir -Parent) | Out-Null
    Move-Item -Force $StageDistDir $DistDir
    if (Test-Path $OldDistDir) {
        Remove-Item -Recurse -Force $OldDistDir
    }
    if (Test-Path $StageParent) {
        Remove-Item -Force $StageParent -ErrorAction SilentlyContinue
    }
}

try {
    Invoke-StageCleanup
    New-Item -ItemType Directory -Force -Path $StageBuildDir, $StageDistDir | Out-Null

    $CMake = if ($env:CPP_CMAKE_CMD) { $env:CPP_CMAKE_CMD } else { "cmake" }
    & $CMake -S $RootDir -B $StageBuildDir -G $(if ($env:NMR5_CMAKE_GENERATOR) { $env:NMR5_CMAKE_GENERATOR } else { "Ninja" })
    & $CMake --build $StageBuildDir
    & ctest --test-dir $StageBuildDir --output-on-failure
    & $CMake --install $StageBuildDir --prefix $InstallDir

    $ExePath = Join-Path $InstallDir "bin\nmr5_rtu.exe"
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
        $QmlDir = Join-Path $RootDir "qml"
        & $WinDeployQt --qmldir $QmlDir $ExePath
    }

    Copy-Item -Force $ExePath (Join-Path $StageDistDir "nmr5_rtu.exe")
    Compress-Archive -Path (Join-Path $InstallDir "*") -DestinationPath (Join-Path $StageDistDir "nmr5-rtu-$Version-w11-$Arch.zip")
    Publish-Dist
    if (Test-Path $BuildDir) {
        Remove-Item -Recurse -Force $BuildDir
    }
    if (Test-Path $StageBuildDir) {
        Remove-Item -Recurse -Force $StageBuildDir
    }
    Write-Output "Build finished. Products in: $DistDir"
} catch {
    Invoke-StageCleanup
    throw
}
