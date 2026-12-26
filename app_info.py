"""Name, version, links, build label and error log of the app (Rust lib.rs)."""

import json
import os
import re
import sys
import traceback
from datetime import date, datetime
from pathlib import Path

# Qt application name (QCoreApplication); the settings file is named by SETTINGS_ORG and APP_SLUG, not by it.
# APP_TITLE is what the user sees.
APP_NAME = "NMR5 RTU"
APP_TITLE = "NMR5 RTU BitByte (Python)"
APP_SLUG = "nmr5-rtu-bitbyte-python"
APP_VERSION = "2.0.1"
APP_AUTHOR = "Mauricio Menon"
# SPDX GPL-2.0-or-later, as in pyproject.toml; full text in LICENSE (shipped in every product).
APP_LICENSE = "GPL v2 ou posterior"
APP_URL = "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python"
APP_GITLAB_URL = "https://gitlab.com/mauricio.menon/nmr5_rtu_bitbyte_python"
# After the name of every other window ("Sobre - NMR5 RTU BitByte"), as in the Rust app.
APP_SHORT_NAME = "NMR5 RTU BitByte"
# Short window title, same pattern in every NMR5 RTU BitByte app; the details are in Ajuda > Sobre.
APP_LANGUAGE = "Python"
APP_WINDOW_TITLE = f"{APP_SHORT_NAME} {APP_VERSION} - {APP_LANGUAGE}"
# Name of the installed .desktop file (Wayland takes the window icon from it) and folder of the settings file.
DESKTOP_FILE = APP_SLUG
SETTINGS_ORG = "NMR5"
APP_FUNCTION = "Conversão BITBYTE/PNTNO, calculadora analógica, UTRs e cabos do SCADA NMR5."
# Written next to this file by the official build (scripts/python); absent in a source run ("dev").
BUILD_INFO_PATH = Path(__file__).with_name("build_info.json")
# Error log, the same rule as the Rust app (lib.rs): the exe runs without a console, so errors go to this file too.
LOG_FILE = "nmr5-rtu-bitbyte-python-erro.log"


def sub_window_title(name):
    """Title of a window other than the main one: "<name> - NMR5 RTU BitByte" (Rust lib.rs sub_window_title)."""
    return f"{name} - {APP_SHORT_NAME}"


def build_label(path=BUILD_INFO_PATH):
    """'commit <full hash> - AAAA-MM-DD' from the file the official build writes, else 'dev'."""
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
        commit = str(info["commit"])
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            return "dev"
        return f"commit {commit} - {date.fromisoformat(info['date']).isoformat()}"
    except (OSError, ValueError, KeyError, TypeError):
        return "dev"


def log_dir():
    """Folder of the error log: Windows %LOCALAPPDATA%\\NMR5, else $XDG_STATE_HOME/nmr5 or ~/.local/state/nmr5."""
    env = os.environ
    if sys.platform == "win32":
        return Path(env["LOCALAPPDATA"], "NMR5") if env.get("LOCALAPPDATA") else None
    if env.get("XDG_STATE_HOME"):
        return Path(env["XDG_STATE_HOME"], "nmr5")
    return Path(env["HOME"], ".local", "state", "nmr5") if env.get("HOME") else None


def append_log(folder, report):
    """Append one report to the log in `folder` (created if missing). A log that cannot be written says so on stderr
    and the app goes on."""
    try:
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / LOG_FILE, "a", encoding="utf-8") as log:
            log.write(report + "\n")
    except OSError as error:
        print(f"log nao gravado: {error}", file=sys.stderr)


def log_error(text, echo=True):
    """A problem a run without a terminal would lose: on stderr (`echo`) and in the log, after a line with the time
    and the version."""
    if echo:
        print(text, file=sys.stderr)
    folder = log_dir()
    if folder is not None:
        append_log(folder, f"---- {datetime.now().isoformat(' ', 'seconds')}, versao {APP_VERSION}\n{text}")


def log_exception(kind, value, tb):
    """sys.excepthook (the Rust panic hook): the traceback goes to the log, then Python's own hook prints it."""
    log_error("".join(traceback.format_exception(kind, value, tb)).rstrip(), echo=False)
    sys.__excepthook__(kind, value, tb)
