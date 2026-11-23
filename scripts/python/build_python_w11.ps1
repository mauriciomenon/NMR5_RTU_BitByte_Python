param()

$ErrorActionPreference = "Stop"

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
# uv and the version lookup resolve the project from the cwd.
Set-Location $RootDir
# No __pycache__ in the source tree.
$env:PYTHONDONTWRITEBYTECODE = "1"
# Names pinned by tests\test_version.py (same slug as pyproject.toml, same display name as the app).
$Slug = "nmr5-rtu-bitbyte-python"
$DisplayName = "NMR5 RTU BitByte (Python)"
$Version =(& uv run python -c "from pathlib import Path; import tomllib; print(tomllib.loads(Path('pyproject.toml').read_text(encoding='utf-8'))['project']['version'])").Trim()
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
    # Windows version resource of the app exe (Properties > Details), from the pyproject.toml version.
    if ($Version -notmatch '^\d+\.\d+\.\d+$') { throw "Version '$Version' is not MAJOR.MINOR.PATCH" }
    # Commit and UTC date shown in Ajuda > Sobre (the app reads build_info.json beside it); the commit count is the
    # 4th number of the exe version.
    $BuildNumber = [int]"$(& git -C $RootDir rev-list --count HEAD)".Trim()
    if ($LASTEXITCODE) { throw "git rev-list failed ($LASTEXITCODE)" }
    $Commit = "$(& git -C $RootDir rev-parse HEAD)".Trim()
    if ($LASTEXITCODE) { throw "git rev-parse failed ($LASTEXITCODE)" }
    $BuildInfo = Join-Path $StageBuildDir "build_info.json"
    [IO.File]::WriteAllText($BuildInfo, "{`"build`": $BuildNumber, `"commit`": `"$Commit`", `"date`": `"$([DateTime]::UtcNow.ToString('yyyy-MM-dd'))`"}`n")
    $VersionTuple = ($Version -split '\.') -join ', '
    $VersionFile = Join-Path $StageBuildDir "version_info.txt"
    @(
        "VSVersionInfo("
        "  ffi=FixedFileInfo(filevers=($VersionTuple, $BuildNumber), prodvers=($VersionTuple, $BuildNumber), mask=0x3f, flags=0x0,"
        "                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),"
        "  kids=["
        "    StringFileInfo([StringTable('040904B0', ["
        "      StringStruct('CompanyName', 'Mauricio Menon'),"
        "      StringStruct('FileDescription', '$DisplayName'),"
        "      StringStruct('FileVersion', '$Version'),"
        "      StringStruct('InternalName', '$Slug'),"
        "      StringStruct('OriginalFilename', '$Slug.exe'),"
        "      StringStruct('ProductName', '$DisplayName'),"
        "      StringStruct('ProductVersion', '$Version')])]),"
        "    VarFileInfo([VarStruct('Translation', [1033, 1200])])"
        "  ]"
        ")"
    ) | Set-Content -Encoding utf8 -LiteralPath $VersionFile
    # One onedir build: the app folder goes into the zip, the single-file exe and the installer.
    & uv run pyinstaller `
        --noconfirm `
        --clean `
        --onedir `
        --noconsole `
        --name $Slug `
        --icon (Join-Path $RootDir "assets\process-icon1.ico") `
        --version-file $VersionFile `
        --distpath (Join-Path $StageBuildDir "dist") `
        --workpath (Join-Path $StageBuildDir "work") `
        --specpath (Join-Path $StageBuildDir "spec") `
        --add-data "$(Join-Path $RootDir 'style.qss');." `
        --add-data "$(Join-Path $RootDir 'guia');guia" `
        --add-data "$(Join-Path $RootDir 'assets\process-icon1.ico');assets" `
        --add-data "$(Join-Path $RootDir 'data');data" `
        --add-data "$BuildInfo;." `
        (Join-Path $RootDir "SCADA_NMR5_tool.py")
    if ($LASTEXITCODE) { throw "pyinstaller failed ($LASTEXITCODE)" }

    $AppDir = Join-Path $StageBuildDir "dist\$Slug"
    $AppExe = Join-Path $AppDir "$Slug.exe"
    if (-not (Test-Path $AppExe)) {
        throw "Executable not found: $AppExe"
    }
    # GPL text beside the exe: it goes into the zip, the single-file exe and the installer.
    Copy-Item -LiteralPath (Join-Path $RootDir "LICENSE") -Destination $AppDir

    $ProductBase = "$Slug-$Version-w11-$Arch"
    $ZipPath = Join-Path $StageDistDir "$ProductBase.zip"
    Compress-Archive -Path $AppDir -DestinationPath $ZipPath
    # Single-file exe: the shared launcher (tools\sfx, same in the Java and C++ repos) + the zip above.
    & (Join-Path $RootDir "tools\sfx\make_single_exe.ps1") `
        -Launcher (Join-Path $RootDir "tools\sfx\bin\nmr5_sfx_launcher-$Arch.exe") `
        -Zip $ZipPath -CacheId "$Slug-$Version" -ExeRel "$Slug\$Slug.exe" `
        -Out (Join-Path $StageDistDir "$ProductBase.exe") -VersionFrom $AppExe

    # Installer (Program Files, Start menu shortcut, uninstaller): needs NSIS, version in tools\versions.env.
    $MakeNsis = @("makensis.exe", (Join-Path ${env:ProgramFiles(x86)} "NSIS\makensis.exe")) |
        ForEach-Object { Get-Command $_ -CommandType Application -ErrorAction SilentlyContinue } |
        Select-Object -First 1
    if ($MakeNsis) {
        Write-Output "Tool: makensis $(& $MakeNsis.Source /VERSION) at $($MakeNsis.Source)"
        $InstallerPath = Join-Path $StageDistDir "$ProductBase-installer.exe"
        & $MakeNsis.Source /V2 "/DAPP_NAME=$DisplayName" "/DAPP_SLUG=$Slug" "/DAPP_VERSION=$Version" "/DAPP_DIR=$AppDir" "/DOUT_FILE=$InstallerPath" (Join-Path $PSScriptRoot "nmr5_rtu_installer.nsi")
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
