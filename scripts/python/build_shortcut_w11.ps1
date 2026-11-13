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
