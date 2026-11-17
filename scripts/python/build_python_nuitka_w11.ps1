param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
# uv and the version lookup resolve the project from the cwd.
Set-Location $RootDir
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
$DistDir = Join-Path $RootDir "dist\w11\$Arch\nuitka"
$StageParent = Join-Path $RootDir "dist\.stage"
$StageDistDir = Join-Path $StageParent "python-nuitka-w11-$Arch-$PID"
$OldDistDir = "$DistDir.previous.$PID"
$ProductName = "nmr5-rtu-bitbyte-python-nuitka"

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
    # Build number (commit count) and UTC date shown in Ajuda > Sobre; the app reads build_info.json beside it.
    $BuildNumber = [int]"$(& git -C $RootDir rev-list --count HEAD)".Trim()
    if ($LASTEXITCODE) { throw "git rev-list failed ($LASTEXITCODE)" }
    $BuildInfo = Join-Path $StageBuildDir "build_info.json"
    [IO.File]::WriteAllText($BuildInfo, "{`"build`": $BuildNumber, `"date`": `"$([DateTime]::UtcNow.ToString('yyyy-MM-dd'))`"}`n")
    & uv run python -m nuitka `
        --assume-yes-for-downloads `
        --standalone `
        --enable-plugin=pyqt6 `
        --windows-console-mode=disable `
        --output-dir=$StageBuildDir `
        --output-filename=$ProductName `
        --include-data-files="$(Join-Path $RootDir 'style.qss')=style.qss" `
        --include-data-dir="$(Join-Path $RootDir 'guia')=guia" `
        --include-data-files="$BuildInfo=build_info.json" `
        (Join-Path $RootDir "SCADA_NMR5_tool.py")
    if ($LASTEXITCODE) { throw "nuitka failed ($LASTEXITCODE)" }

    $RuntimeDir = Join-Path $StageBuildDir "SCADA_NMR5_tool.dist"
    $ExePath = Join-Path $RuntimeDir "$ProductName.exe"
    if (-not (Test-Path $ExePath)) {
        throw "Executable not found: $ExePath"
    }

    # A standalone exe needs its DLLs beside it: ship only the runtime dir, no loose copy.
    Copy-Item -Recurse -Force $RuntimeDir (Join-Path $StageDistDir "${ProductName}_runtime")
    Compress-Archive -Path (Join-Path $StageDistDir "*") -DestinationPath (Join-Path $StageDistDir "$ProductName-$Version-w11-$Arch.zip")

    Publish-Dist
    if (Test-Path $BuildDir) {
        Remove-Item -Recurse -Force $BuildDir
    }
    if (Test-Path $StageBuildDir) {
        Remove-Item -Recurse -Force $StageBuildDir
    }
    Write-Output "Python Nuitka Windows build finished. Products in: $DistDir"
} catch {
    Invoke-StageCleanup
    throw
}
