param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("amd64", "arm64")]
    [string]$Arch
)

# Backend of the root shortcuts build_w11_<arch>.ps1:
# host check, clean, tests, PyInstaller build, product list.
$ErrorActionPreference = "Stop"

$HostArch = "$env:PROCESSOR_ARCHITECTURE".ToLowerInvariant()
if ($env:OS -ne "Windows_NT" -or $HostArch -ne $Arch) {
    [Console]::Error.WriteLine("This shortcut builds w11/$Arch only; this host is $env:OS/$HostArch. Cross builds are not supported.")
    exit 2
}

$RootDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $RootDir
$DistDir = Join-Path $RootDir "dist\w11\$Arch"

# Bootstrap: pinned tools from tools\versions.env. Only this process is changed
# (PATH and UV_* below); nothing is installed globally. Exit 3 = tool missing.
$Versions = Get-Content -Raw (Join-Path $RootDir "tools\versions.env") | ConvertFrom-StringData
$UvVersion = $Versions.UV_VERSION
$UvDir = Join-Path $RootDir ".tools\uv-$UvVersion"
$UvBin = Join-Path $UvDir "uv.exe"
if (-not (Test-Path $UvBin)) {
    # Repo-local uv: official release asset for this host, checked against the manifest SHA-256.
    $UvKey = "WINDOWS_" + $Arch.ToUpperInvariant()
    $UvUrl = $Versions["UV_URL_$UvKey"]
    $UvSha = $Versions["UV_SHA256_$UvKey"]
    $UvArchive = "$UvDir.download.zip"
    New-Item -ItemType Directory -Force -Path (Join-Path $RootDir ".tools") | Out-Null
    $Downloaded = $true
    try {
        $ProgressPreference = "SilentlyContinue"
        Invoke-WebRequest -Uri $UvUrl -OutFile $UvArchive -UseBasicParsing
    } catch {
        $Downloaded = $false
        $DownloadError = $_.Exception.Message
    }
    if ($Downloaded) {
        $GotSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $UvArchive).Hash.ToLowerInvariant()
        if ($GotSha -ne $UvSha) {
            Remove-Item -Force -LiteralPath $UvArchive
            [Console]::Error.WriteLine("SHA-256 mismatch for ${UvUrl}: got $GotSha, expected $UvSha. Download deleted.")
            exit 3
        }
        if (Test-Path "$UvDir.partial") { Remove-Item -Recurse -Force -LiteralPath "$UvDir.partial" }
        Expand-Archive -LiteralPath $UvArchive -DestinationPath "$UvDir.partial"
        Remove-Item -Force -LiteralPath $UvArchive
        Move-Item -LiteralPath "$UvDir.partial" -Destination $UvDir
        Write-Output "Tool: uv downloaded from $UvUrl (sha256 $GotSha verified)"
    } else {
        if (Test-Path $UvArchive) { Remove-Item -Force -LiteralPath $UvArchive }
        # No download (offline): a system uv is accepted only at the exact pinned version.
        $UvCommand = Get-Command uv -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        $SystemVersion = if ($UvCommand) { ("$(& $UvCommand.Source --version)" -split " ")[1] } else { "" }
        if ($SystemVersion -ne $UvVersion) {
            [Console]::Error.WriteLine("Could not download $UvUrl ($DownloadError) and no uv $UvVersion on PATH. Run:")
            [Console]::Error.WriteLine("  winget install -e --id astral-sh.uv --version $UvVersion")
            exit 3
        }
        $UvBin = $UvCommand.Source
    }
}
$UvFound = ("$(& $UvBin --version)" -split " ")[1]
if ($LASTEXITCODE) { throw "uv --version failed ($LASTEXITCODE)" }
if ($UvFound -ne $UvVersion) {
    [Console]::Error.WriteLine("$UvBin reports uv $UvFound, expected $UvVersion. Delete $UvDir and run again.")
    exit 3
}
$env:PATH = "$(Split-Path -Parent $UvBin);$env:PATH"
# uv downloads this exact CPython into .tools\ so every OS builds with the same interpreter.
$env:UV_PYTHON = $Versions.PYTHON_BUILD_VERSION
$env:UV_PYTHON_PREFERENCE = "only-managed"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $RootDir ".tools\python"
$env:UV_PYTHON_INSTALL_BIN = "0"
$env:UV_PYTHON_INSTALL_REGISTRY = "0"
Write-Output "Tool: uv $UvFound at $UvBin"

# NSIS for the installer: the pinned official zip in .tools, SHA-256 checked. The release shortcut
# requires the installer, so a machine without NSIS fails here instead of publishing exe + zip only.
$NsisVersion = $Versions.NSIS_VERSION
$NsisDir = Join-Path $RootDir ".tools\nsis-$NsisVersion"
$MakeNsis = Join-Path $NsisDir "makensis.exe"
if (-not (Test-Path $MakeNsis)) {
    $NsisZip = "$NsisDir.download.zip"
    try {
        $ProgressPreference = "SilentlyContinue"
        # SourceForge answers the default browser-like user agent with an HTML page, not the file.
        Invoke-WebRequest -Uri $Versions.NSIS_URL -OutFile $NsisZip -UseBasicParsing -UserAgent "curl/8.0"
    } catch {
        [Console]::Error.WriteLine("Could not download $($Versions.NSIS_URL): $($_.Exception.Message)")
        [Console]::Error.WriteLine("Unpack that zip (SHA-256 $($Versions.NSIS_SHA256)) so that $MakeNsis exists.")
        exit 3
    }
    $GotSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $NsisZip).Hash.ToLowerInvariant()
    if ($GotSha -ne $Versions.NSIS_SHA256) {
        Remove-Item -Force -LiteralPath $NsisZip
        [Console]::Error.WriteLine("SHA-256 mismatch for $($Versions.NSIS_URL): got $GotSha, expected $($Versions.NSIS_SHA256). Download deleted.")
        exit 3
    }
    if (Test-Path "$NsisDir.partial") { Remove-Item -Recurse -Force -LiteralPath "$NsisDir.partial" }
    Expand-Archive -LiteralPath $NsisZip -DestinationPath "$NsisDir.partial"
    Remove-Item -Force -LiteralPath $NsisZip
    # The zip holds one top-level folder (nsis-<version>).
    Move-Item -LiteralPath (Get-ChildItem -LiteralPath "$NsisDir.partial" -Directory | Select-Object -First 1).FullName -Destination $NsisDir
    Remove-Item -Recurse -Force -LiteralPath "$NsisDir.partial"
    Write-Output "Tool: NSIS downloaded from $($Versions.NSIS_URL) (sha256 $GotSha verified)"
}
$NsisFound = "$(& $MakeNsis /VERSION)".Trim()
if ($LASTEXITCODE) { throw "makensis /VERSION failed ($LASTEXITCODE)" }
if ($NsisFound -ne "v$NsisVersion") {
    [Console]::Error.WriteLine("$MakeNsis reports $NsisFound, expected v$NsisVersion. Delete $NsisDir and run again.")
    exit 3
}
$env:PATH = "$NsisDir;$env:PATH"
$env:NMR5_REQUIRE_INSTALLER = "1"
Write-Output "Tool: makensis $NsisFound at $MakeNsis"

# Release products come only from committed sources, so the printed commit names exactly what was packaged.
if (Test-Path (Join-Path $RootDir ".git")) {
    $Dirty = & git -C $RootDir status --porcelain --untracked-files=no
    if ($LASTEXITCODE) { throw "git status failed ($LASTEXITCODE)" }
    if ($Dirty) {
        [Console]::Error.WriteLine("Uncommitted changes; commit or stash them before building release products:")
        $Dirty | ForEach-Object { [Console]::Error.WriteLine($_) }
        exit 2
    }
    Write-Output "Source: $(& git -C $RootDir describe --tags --always) ($(& git -C $RootDir rev-parse HEAD))"
}

# Clean intermediates. dist\w11\<arch> is replaced only after tests and packaging pass
# (Publish-Dist in build_python_w11.ps1), which also keeps the optional nuitka\ products.
$Stale = @(Get-ChildItem -Path $RootDir -Directory -Filter "build.stage.*")
$Stale += @("build", "dist\.stage", ".pytest_cache", ".ruff_cache", "__pycache__", "tests\__pycache__" | ForEach-Object { Join-Path $RootDir $_ } | Where-Object { Test-Path $_ } | Get-Item -Force)
foreach ($Item in $Stale) {
    Remove-Item -Recurse -Force -LiteralPath $Item.FullName
}

$env:UV_CACHE_DIR = if ($env:UV_CACHE_DIR) { $env:UV_CACHE_DIR } else { Join-Path $env:TEMP "hitachi-nmr5-uv-cache" }
# Every uv call of this build (sync, tests, version lookup, PyInstaller) fails if uv.lock does not match
# pyproject.toml, instead of re-locking in the middle of a release build.
$env:UV_LOCKED = "1"
# No __pycache__ or .pytest_cache in the source tree: after the build only dist\, .tools\ and .venv\ are left.
$env:PYTHONDONTWRITEBYTECODE = "1"
& uv sync --dev
if ($LASTEXITCODE) { throw "uv sync failed ($LASTEXITCODE)" }
& uv run python -c "import sys; from importlib.metadata import version as v; print('Tool: python', sys.version.split()[0], 'at', sys.base_prefix); print('Tool: PyQt6', v('PyQt6'), '+ PyInstaller', v('pyinstaller'), '(uv.lock)')"
if ($LASTEXITCODE) { throw "python provenance check failed ($LASTEXITCODE)" }

$env:QT_QPA_PLATFORM = "offscreen"
& uv run pytest tests -q -p no:cacheprovider
$TestExit = $LASTEXITCODE
Remove-Item Env:QT_QPA_PLATFORM
if ($TestExit) { throw "pytest failed ($TestExit)" }

& (Join-Path $PSScriptRoot "build_python_w11.ps1")

Write-Output "Products in ${DistDir}:"
Get-ChildItem -Path $DistDir -File | ForEach-Object {
    "{0,8} MB  {1}" -f ($_.Length / 1MB).ToString("N1", [cultureinfo]::InvariantCulture), $_.Name
}
