# Rebuild the prebuilt single-file launcher (tools/sfx/bin/nmr5_sfx_launcher-<arch>.exe) with MSVC.
# Only needed when sfx_launcher.cpp or the app icon changes; packaging itself uses the committed exe.
# Usage: powershell -File tools\sfx\build_launcher.ps1 [-Arch amd64|arm64] [-Icon path\to\app.ico]
param(
    [ValidateSet('amd64', 'arm64')] [string]$Arch = 'amd64',
    [string]$Icon = (Join-Path $PSScriptRoot '..\..\assets\process-icon1.ico')
)
$ErrorActionPreference = 'Stop'

$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
if (-not (Test-Path -LiteralPath $vswhere)) { throw "vswhere not found: $vswhere (install Visual Studio with the C++ workload)" }
$vsRoot = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if ($LASTEXITCODE -ne 0 -or -not $vsRoot) { throw 'No Visual Studio installation with the C++ tools found' }
$vcvarsall = Join-Path $vsRoot 'VC\Auxiliary\Build\vcvarsall.bat'
if (-not (Test-Path -LiteralPath $vcvarsall)) { throw "vcvarsall.bat not found: $vcvarsall" }

$hostIsArm = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64'
$vcArch = if ($Arch -eq 'amd64') { if ($hostIsArm) { 'arm64_x64' } else { 'x64' } } else { if ($hostIsArm) { 'arm64' } else { 'x64_arm64' } }

$iconPath = (Resolve-Path -LiteralPath $Icon).Path
$source = Join-Path $PSScriptRoot 'sfx_launcher.cpp'
$binDir = Join-Path $PSScriptRoot 'bin'
$out = Join-Path $binDir "nmr5_sfx_launcher-$Arch.exe"
$work = Join-Path ([System.IO.Path]::GetTempPath()) "nmr5_sfx_build_$Arch"
New-Item -ItemType Directory -Force -Path $binDir, $work | Out-Null
Set-Content -LiteralPath (Join-Path $work 'app.rc') -Value ('1 ICON "' + ($iconPath -replace '\\', '\\') + '"') -Encoding ascii

# A generated .cmd keeps vcvarsall and the tools in one cmd session without nested quoting.
$steps = @(
    '@echo off',
    "call `"$vcvarsall`" $vcArch || exit /b 1",
    "cl /nologo /std:c++20 /O2 /MT /EHsc /W4 /DUNICODE /D_UNICODE /c `"$source`" /Fo`"$work\sfx_launcher.obj`" || exit /b 1",
    "rc /nologo /fo `"$work\app.res`" `"$work\app.rc`" || exit /b 1",
    "link /nologo /SUBSYSTEM:WINDOWS /OUT:`"$out`" `"$work\sfx_launcher.obj`" `"$work\app.res`" user32.lib || exit /b 1"
)
$buildCmd = Join-Path $work 'build.cmd'
Set-Content -LiteralPath $buildCmd -Value $steps -Encoding ascii
& $env:ComSpec /d /c $buildCmd
if ($LASTEXITCODE -ne 0) { throw "Launcher build failed with exit code $LASTEXITCODE" }
Write-Output ('{0}: {1:N0} KB' -f $out, ((Get-Item -LiteralPath $out).Length / 1KB))
