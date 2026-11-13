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
