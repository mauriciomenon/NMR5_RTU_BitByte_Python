# NMR5 RTU validation matrix

This file records what was actually validated for the C++/Qt slice and what is
still pending on each target platform.

## Artifact types

- `build_<os>`: clean build, tests, packaging and final `build/` cleanup.
- `build_run_<os>`: same as `build_<os>`, then starts the generated executable.
- Final artifacts live under `dist/<os>/<arch>/`.

## Current status

| Platform | Build | Tests | Runtime log | Package | Notes |
| --- | --- | --- | --- | --- | --- |
| macOS arm64, Homebrew Qt | OK | OK | OK | OK | 2026-10-05: clean build via `build_macos.sh` with Qt 6.11.0 official installer; dmg checksum verified, packaged binary runtime log OK, visual capture OK. Earlier runs used Homebrew Qt. |
| Debian amd64/arm64 | Pending | Pending | Pending | Pending | Needs distro validation with Qt packages from apt. |
| Artix amd64/arm64 | Pending | Pending | Pending | Pending | Needs distro validation with Qt packages from pacman. |
| Windows 11 amd64/arm64 | Pending | Pending | Pending | Pending | Needs validation with MSVC, Qt and `windeployqt`. |

## macOS command set

```bash
cd cpp
./build_macos.sh
./check_runtime_log_macos.sh dist/macos/arm64/nmr5_rtu /tmp/nmr5-runtime-check.log
./check_visual_smoke_macos.sh dist/macos/arm64/nmr5_rtu /tmp/nmr5-visual-smoke.png /tmp/nmr5-visual-smoke.log
```

Validated outputs:

- `dist/macos/<arch>/nmr5_rtu`
- `dist/macos/<arch>/NMR5 RTU.app`
- `dist/macos/<arch>/nmr5-rtu-0.2.0-macos-with-qt.zip`
- `dist/macos/<arch>/nmr5-rtu-0.2.0-macos-with-qt.dmg` when supported by `hdiutil`

## Debian command set

```bash
cd cpp
./build_debian.sh
```

Expected outputs: executable, `.zip` and `.deb` in `dist/debian/<arch>/`.

## Artix command set

```bash
cd cpp
./build_arch.sh
```

Expected outputs: executable, `.zip` and installable `.tar.zst` in `dist/arch/<arch>/`.

## Windows 11 command set

Run from a Visual Studio developer shell with Qt on PATH:

```powershell
cd cpp
powershell -NoProfile -ExecutionPolicy Bypass -File .\build_w11.ps1
```

Expected outputs: `.exe` and `.zip` in `dist/w11/<arch>/`. Installer is not
generated in this slice.

## Release gate

Before treating a platform as release-ready, record:

- OS version and architecture.
- Qt version and install source.
- Compiler and CMake generator.
- Build, test and package command results.
- Artifact path and size.
- Runtime smoke result from either `check_runtime_log_macos.sh` or a platform-specific
  equivalent.
