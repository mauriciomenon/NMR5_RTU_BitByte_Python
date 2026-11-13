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

# Clean intermediates and old products. dist\w11\<arch>\nuitka is kept:
# this shortcut does not rebuild the optional Nuitka products.
$Stale = @(Get-ChildItem -Path $RootDir -Directory -Filter "build.stage.*")
$Stale += @("build", "dist\.stage", ".pytest_cache", ".ruff_cache" | ForEach-Object { Join-Path $RootDir $_ } | Where-Object { Test-Path $_ } | Get-Item -Force)
if (Test-Path $DistDir) {
    $Stale += @(Get-ChildItem -Path $DistDir -Force | Where-Object { $_.Name -ne "nuitka" })
}
foreach ($Item in $Stale) {
    Remove-Item -Recurse -Force -LiteralPath $Item.FullName
}

$env:UV_CACHE_DIR = if ($env:UV_CACHE_DIR) { $env:UV_CACHE_DIR } else { Join-Path $env:TEMP "hitachi-nmr5-uv-cache" }
& uv sync --frozen --dev
if ($LASTEXITCODE) { throw "uv sync failed ($LASTEXITCODE)" }
& uv run --frozen python -c "import sys; from importlib.metadata import version as v; print('Tool: python', sys.version.split()[0], 'at', sys.base_prefix); print('Tool: PyQt6', v('PyQt6'), '+ PyInstaller', v('pyinstaller'), '(uv.lock)')"
if ($LASTEXITCODE) { throw "python provenance check failed ($LASTEXITCODE)" }

$env:QT_QPA_PLATFORM = "offscreen"
& uv run pytest tests -q
$TestExit = $LASTEXITCODE
Remove-Item Env:QT_QPA_PLATFORM
if ($TestExit) { throw "pytest failed ($TestExit)" }

& (Join-Path $PSScriptRoot "build_python_w11.ps1")

Write-Output "Products in ${DistDir}:"
Get-ChildItem -Path $DistDir -File | ForEach-Object {
    "{0,8} MB  {1}" -f ($_.Length / 1MB).ToString("N1", [cultureinfo]::InvariantCulture), $_.Name
}
