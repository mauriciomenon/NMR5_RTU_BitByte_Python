param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Version = (& uv run python -c "from pathlib import Path; import tomllib; print(tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))['project']['version'])").Trim()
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
$StageDistDir = Join-Path $StageParent "python-w11-$Arch-$PID"
$OldDistDir = "$DistDir.previous.$PID"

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

    $Env:UV_CACHE_DIR = if ($Env:UV_CACHE_DIR) { $Env:UV_CACHE_DIR } else { Join-Path $env:TEMP "hitachi-nmr5-uv-cache" }
    & uv run pyinstaller `
        --noconfirm `
        --clean `
        --onefile `
        --noconsole `
        --name nmr5_rtu `
        --distpath (Join-Path $StageBuildDir "dist") `
        --workpath (Join-Path $StageBuildDir "work") `
        --specpath (Join-Path $StageBuildDir "spec") `
        --add-data "$(Join-Path $RootDir 'style.qss');." `
        (Join-Path $RootDir "SCADA_NMR5_tool.py")

    $ExePath = Join-Path $StageBuildDir "dist\nmr5_rtu.exe"
    if (-not (Test-Path $ExePath)) {
        throw "Executable not found: $ExePath"
    }

    Copy-Item -Force $ExePath (Join-Path $StageDistDir "nmr5_rtu.exe")
    Compress-Archive -Path (Join-Path $StageDistDir "nmr5_rtu.exe") -DestinationPath (Join-Path $StageDistDir "nmr5-rtu-pyqt-$Version-w11-$Arch.zip")

    Publish-Dist
    if (Test-Path $BuildDir) {
        Remove-Item -Recurse -Force $BuildDir
    }
    if (Test-Path $StageBuildDir) {
        Remove-Item -Recurse -Force $StageBuildDir
    }
    Write-Output "Python Windows build finished. Products in: $DistDir"
} catch {
    Invoke-StageCleanup
    throw
}
