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
    # Nuitka products live in dist\w11\<arch>\nuitka; a PyInstaller publish must not drop them.
    $OldNuitka = Join-Path $OldDistDir "nuitka"
    if ((Test-Path $OldNuitka) -and -not (Test-Path (Join-Path $DistDir "nuitka"))) {
        Move-Item $OldNuitka (Join-Path $DistDir "nuitka")
    }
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
    # Windows version resource of nmr5_rtu.exe (Properties > Details), from the pyproject.toml version.
    if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Version '$Version' is not MAJOR.MINOR.PATCH" }
    $VersionTuple = ($Version -split '\.') -join ', '
    $VersionFile = Join-Path $StageBuildDir "version_info.txt"
    @(
        "VSVersionInfo("
        "  ffi=FixedFileInfo(filevers=($VersionTuple, 0), prodvers=($VersionTuple, 0), mask=0x3f, flags=0x0,"
        "                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),"
        "  kids=["
        "    StringFileInfo([StringTable('040904B0', ["
        "      StringStruct('CompanyName', 'Mauricio Menon'),"
        "      StringStruct('FileDescription', 'NMR5 RTU (PyQt6)'),"
        "      StringStruct('FileVersion', '$Version'),"
        "      StringStruct('InternalName', 'nmr5_rtu'),"
        "      StringStruct('OriginalFilename', 'nmr5_rtu.exe'),"
        "      StringStruct('ProductName', 'NMR5 RTU PyQt6'),"
        "      StringStruct('ProductVersion', '$Version')])]),"
        "    VarFileInfo([VarStruct('Translation', [1033, 1200])])"
        "  ]"
        ")"
    ) | Set-Content -Encoding utf8 -LiteralPath $VersionFile
    # Two builds: "onefile" is the single double-click exe, "onedir" is the app folder for the zip.
    foreach ($Mode in "onefile", "onedir") {
        & uv run pyinstaller `
            --noconfirm `
            --clean `
            "--$Mode" `
            --noconsole `
            --name nmr5_rtu `
            --icon (Join-Path $RootDir "assets\process-icon1.ico") `
            --version-file $VersionFile `
            --distpath (Join-Path $StageBuildDir "dist-$Mode") `
            --workpath (Join-Path $StageBuildDir "work-$Mode") `
            --specpath (Join-Path $StageBuildDir "spec-$Mode") `
            --add-data "$(Join-Path $RootDir 'style.qss');." `
            (Join-Path $RootDir "SCADA_NMR5_tool.py")
        if ($LASTEXITCODE) { throw "pyinstaller --$Mode failed ($LASTEXITCODE)" }
    }

    $ExePath = Join-Path $StageBuildDir "dist-onefile\nmr5_rtu.exe"
    $AppDir = Join-Path $StageBuildDir "dist-onedir\nmr5_rtu"
    foreach ($Product in $ExePath, (Join-Path $AppDir "nmr5_rtu.exe")) {
        if (-not (Test-Path $Product)) {
            throw "Executable not found: $Product"
        }
    }

    $ProductBase = "nmr5-rtu-pyqt-$Version-w11-$Arch"
    Copy-Item -Force $ExePath (Join-Path $StageDistDir "$ProductBase.exe")
    Compress-Archive -Path $AppDir -DestinationPath (Join-Path $StageDistDir "$ProductBase.zip")

    # Installer (Program Files, Start menu shortcut, uninstaller): needs NSIS, version in tools\versions.env.
    $MakeNsis = @("makensis.exe", (Join-Path ${env:ProgramFiles(x86)} "NSIS\makensis.exe")) |
        ForEach-Object { Get-Command $_ -CommandType Application -ErrorAction SilentlyContinue } |
        Select-Object -First 1
    if ($MakeNsis) {
        Write-Output "Tool: makensis $(& $MakeNsis.Source /VERSION) at $($MakeNsis.Source)"
        $InstallerPath = Join-Path $StageDistDir "$ProductBase-installer.exe"
        & $MakeNsis.Source /V2 "/DAPP_VERSION=$Version" "/DAPP_DIR=$AppDir" "/DOUT_FILE=$InstallerPath" (Join-Path $PSScriptRoot "nmr5_rtu_installer.nsi")
        if ($LASTEXITCODE -or -not (Test-Path $InstallerPath)) { throw "makensis failed ($LASTEXITCODE)" }
    } elseif ($env:NMR5_REQUIRE_INSTALLER -eq "1") {
        throw "makensis not found and NMR5_REQUIRE_INSTALLER=1 is enabled. Run: choco install nsis"
    } else {
        Write-Warning "makensis (NSIS) not found. Exe and zip were created. Installer was skipped."
    }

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
