import hashlib
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import SCADA_NMR5_tool


def test_version_matches_pyproject_everywhere():
    # pyproject.toml is the single source of truth for the version.
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    version = pyproject["project"]["version"]

    assert SCADA_NMR5_tool.APP_VERSION == version

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_versions = re.findall(r"Versao atual do pacote: `([^`]+)`", readme)
    assert readme_versions == [version]

    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    project = pyproject["project"]["name"]
    assert [p["version"] for p in lock["package"] if p["name"] == project] == [version]
    assert f"## {version} - " in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_error_log_creates_its_folder_and_appends(tmp_path, monkeypatch, capsys):
    # Same rule as the Rust app (lib.rs log_dir/append_log and the panic hook), in a test folder.
    for name in ("LOCALAPPDATA", "XDG_STATE_HOME"):
        monkeypatch.setenv(name, str(tmp_path / "state"))
    folder = SCADA_NMR5_tool.log_dir()
    assert folder.parent == tmp_path / "state" and folder.name.lower() == "nmr5"
    SCADA_NMR5_tool.log_error("primeiro")
    try:
        raise ValueError("segundo")
    except ValueError as error:
        SCADA_NMR5_tool.log_exception(ValueError, error, error.__traceback__)
    lines = (folder / "nmr5-rtu-bitbyte-python-erro.log").read_text(encoding="utf-8").splitlines()
    assert [line.startswith("---- ") for line in lines[:3]] == [True, False, True]
    assert lines[0].endswith(f", versao {SCADA_NMR5_tool.APP_VERSION}") and lines[1] == "primeiro"
    assert lines[3] == "Traceback (most recent call last):" and lines[-1] == "ValueError: segundo"
    # stderr still gets both: the message, and the traceback from Python's own hook.
    err = capsys.readouterr().err
    assert err.startswith("primeiro\n") and err.rstrip().endswith("ValueError: segundo")
    # A folder that cannot be created (a file is in the way): said on stderr, the app goes on.
    SCADA_NMR5_tool.append_log(folder / "nmr5-rtu-bitbyte-python-erro.log" / "x", "nada")
    assert "log not written" in capsys.readouterr().err


def test_license_is_gpl_2_or_later_everywhere():
    # LICENSE is the GPL v2 text of every NMR5 repo, byte for byte (.gitattributes keeps its CRLF).
    text = (ROOT / "LICENSE").read_bytes()
    assert hashlib.sha256(text).hexdigest() == "189b1af95d661151e054cea10c91b3d754e4de4d3fecfb074c1fb29476f7167b"
    assert text.decode("ascii").split()[:5] == ["GNU", "GENERAL", "PUBLIC", "LICENSE", "Version"]
    assert tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["license"] == (
        "GPL-2.0-or-later"
    )
    assert SCADA_NMR5_tool.APP_LICENSE == "GPL v2 ou posterior"
    # Every product carries LICENSE: the Windows app folder and the Linux PyInstaller folder.
    assert 'Join-Path $RootDir "LICENSE"' in (ROOT / "scripts/python/build_python_w11.ps1").read_text(encoding="utf-8")
    common = (ROOT / "scripts/python/lib/build_common.sh").read_text(encoding="utf-8")
    assert 'install -m 644 "$root_dir/LICENSE"' in common
    # The .deb copyright is plain text with the license line only; no copyright line anywhere the user reads.
    assert '"Licenca: GPL-2.0-or-later. Texto completo em /usr/share/common-licenses/GPL-2."' in common
    for path in ("README.md", "scripts/python/lib/build_common.sh", "scripts/python/nmr5_rtu_installer.nsi"):
        assert "Copyright" not in (ROOT / path).read_text(encoding="utf-8"), path


def test_every_build_ships_the_guide():
    # guia/ (guia.html + img) goes beside the app in the PyInstaller build of every OS.
    scripts = ROOT / "scripts/python"
    assert """--add-data "$(Join-Path $RootDir 'guia');guia\"""" in (scripts / "build_python_w11.ps1").read_text(encoding="utf-8")
    assert '--add-data "$root_dir/guia:guia"' in (scripts / "lib/build_common.sh").read_text(encoding="utf-8")
    assert len(list((ROOT / "guia/img").glob("fig*.png"))) == 22


def test_names_match_everywhere():
    # One slug (files, packages, commands) and one display name (what the user reads) in every file.
    slug = "nmr5-rtu-bitbyte-python"
    display = "NMR5 RTU BitByte (Python)"

    def read(name):
        return (ROOT / name).read_text(encoding="utf-8")

    assert tomllib.loads(read("pyproject.toml"))["project"]["name"] == slug
    assert SCADA_NMR5_tool.APP_SLUG == slug
    assert SCADA_NMR5_tool.APP_TITLE == display
    assert SCADA_NMR5_tool.APP_URL == "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"
    # Qt application name: settings and data paths depend on it, so the rename must not touch it.
    assert SCADA_NMR5_tool.APP_NAME == "NMR5 RTU"

    common = read("scripts/python/lib/build_common.sh")
    assert f'app_slug="{slug}"\n' in common
    assert f'app_display_name="{display}"\n' in common
    w11 = read("scripts/python/build_python_w11.ps1")
    assert f'$Slug = "{slug}"' in w11
    assert f'$DisplayName = "{display}"' in w11

    # Old names are allowed only where an upgrade replaces the old package or install.
    allowed = {
        "scripts/python/build_python_debian.sh": 2,  # comment + Conflicts/Replaces/Provides argument
        "scripts/python/nmr5_rtu_installer.nsi": 2,  # comment + old uninstall key
    }
    scripts = [p for d in ("scripts", "tools") for p in (ROOT / d).rglob("*") if p.suffix in (".sh", ".ps1", ".nsi")]
    scripts += [p for p in ROOT.iterdir() if p.suffix in (".sh", ".ps1")]
    # The root keeps only the official shortcuts; the variants live in scripts/python/.
    assert len(scripts) > 25
    for path in scripts:
        name = path.relative_to(ROOT).as_posix()
        assert path.read_text(encoding="utf-8").count("nmr5-rtu-pyqt") == allowed.get(name, 0), name


def test_toolchain_manifest_matches_readme_and_ci():
    # tools/versions.env is the single source of truth for the tool versions.
    lines = (ROOT / "tools" / "versions.env").read_text(encoding="utf-8").splitlines()
    manifest = dict(line.split("=", 1) for line in lines if line and not line.startswith("#"))
    uv, build, oldest = (manifest[k] for k in ("UV_VERSION", "PYTHON_BUILD_VERSION", "PYTHON_MIN_VERSION"))

    def read(name):
        return (ROOT / name).read_text(encoding="utf-8")

    readme = read("README.md")
    for key, value in manifest.items():
        if key.startswith("UV_URL_"):
            # Download assets live only in the manifest; each must be the pinned release with a hash.
            assert f"/releases/download/{uv}/uv-" in value, key
            assert re.fullmatch(r"[0-9a-f]{64}", manifest[key.replace("UV_URL_", "UV_SHA256_")]), key
        elif key == "NSIS_URL":
            nsis = manifest["NSIS_VERSION"]
            assert value.endswith(f"/{nsis}/nsis-{nsis}.zip"), key
            assert re.fullmatch(r"[0-9a-f]{64}", manifest["NSIS_SHA256"]), key
        elif not key.startswith("UV_SHA256_") and key != "NSIS_SHA256":
            assert f"`{value}`" in readme, f"README.md does not list {key}={value}"

    assert f'requires-python = ">={oldest}"' in read("pyproject.toml")

    ci = read(".github/workflows/ci.yml")
    assert f'version: "{uv}"' in ci
    assert f'python-version: "{build}"' in ci
    workflows = sorted(path.name for path in (ROOT / ".github" / "workflows").iterdir())
    for name in workflows:
        assert re.findall(r"runs-on: (\S+)", read(f".github/workflows/{name}")) == [manifest["CI_RUNNER_IMAGE"]], name
    # Owner rule: builds and packages are local; GitHub only runs light checks.
    assert workflows == ["ci.yml", "publication_check.yml", "secret_scan.yml"], workflows
