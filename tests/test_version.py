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
    for workflow in (ci, read(".github/workflows/secret_scan.yml")):
        assert re.findall(r"runs-on: (\S+)", workflow) == [manifest["CI_RUNNER_IMAGE"]]
    # Owner rule: builds and packages are local; GitHub only runs light checks.
    workflows = sorted(path.name for path in (ROOT / ".github" / "workflows").iterdir())
    assert workflows == ["ci.yml", "secret_scan.yml"], workflows

    # Not executed anywhere today, but kept in step with the GitHub workflow.
    for pipeline in (".gitlab-ci.yml", "bitbucket-pipelines.yml"):
        assert f"image: {manifest['CI_UV_IMAGE']}\n" in read(pipeline), pipeline
