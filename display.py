"""Linux display (REGRA_X11.md): X11 first, Wayland only as a fallback with a warning at start.

Qt 6 tries the platforms of QT_QPA_PLATFORM in order, so "xcb;wayland" gives X11 with Wayland as the fallback. The
decision is made before QApplication: whether X11 can work (DISPLAY, the X server, the system libraries of the xcb
plugin) and, when it cannot, the warning text or, with no Wayland either, the error for stderr (exit code 2).
"""

import ctypes
import os
from dataclasses import dataclass
from pathlib import Path

PLATFORMS = "xcb;wayland"
WAYLAND_FIRST = "wayland;xcb"
TITLE = "Modo de exibição"
FIRST_LINE = "X11 indisponível; usando Wayland."
HELP_URL = "https://github.com/mauriciomenon/NMR5_RTU_BitByte_Python#linux-x11-e-wayland"
# Shows the warning on any platform (as if DISPLAY were missing): screenshots and manual checks only.
PREVIEW_VAR = "NMR5_DISPLAY_WARNING_PREVIEW"

# `ldd PyQt6/Qt6/plugins/platforms/libqxcb.so` of the Debian build (PyQt6 6.12, 2026-11-18): the X11 libraries it
# needs that the package does not carry, with the package of each in Debian/Ubuntu, Fedora/RHEL, Arch and openSUSE.
X11_LIBRARIES = {
    "libxcb.so.1": ("libxcb1", "libxcb", "libxcb", "libxcb1"),
    "libX11.so.6": ("libx11-6", "libX11", "libx11", "libX11-6"),
    "libX11-xcb.so.1": ("libx11-xcb1", "libX11-xcb", "libx11", "libX11-xcb1"),
    "libxkbcommon-x11.so.0": ("libxkbcommon-x11-0", "libxkbcommon-x11", "libxkbcommon-x11", "libxkbcommon-x11-0"),
    "libxcb-cursor.so.0": ("libxcb-cursor0", "xcb-util-cursor", "xcb-util-cursor", "libxcb-cursor0"),
    "libxcb-icccm.so.4": ("libxcb-icccm4", "xcb-util-wm", "xcb-util-wm", "libxcb-icccm4"),
    "libxcb-image.so.0": ("libxcb-image0", "xcb-util-image", "xcb-util-image", "libxcb-image0"),
    "libxcb-keysyms.so.1": ("libxcb-keysyms1", "xcb-util-keysyms", "xcb-util-keysyms", "libxcb-keysyms1"),
    "libxcb-render-util.so.0": ("libxcb-render-util0", "xcb-util-renderutil", "xcb-util-renderutil", "libxcb-render-util0"),
    "libxcb-util.so.1": ("libxcb-util1", "xcb-util", "xcb-util", "libxcb-util1"),
    "libxcb-randr.so.0": ("libxcb-randr0", "libxcb", "libxcb", "libxcb-randr0"),
    "libxcb-render.so.0": ("libxcb-render0", "libxcb", "libxcb", "libxcb-render0"),
    "libxcb-shape.so.0": ("libxcb-shape0", "libxcb", "libxcb", "libxcb-shape0"),
    "libxcb-shm.so.0": ("libxcb-shm0", "libxcb", "libxcb", "libxcb-shm0"),
    "libxcb-sync.so.1": ("libxcb-sync1", "libxcb", "libxcb", "libxcb-sync1"),
    "libxcb-xfixes.so.0": ("libxcb-xfixes0", "libxcb", "libxcb", "libxcb-xfixes0"),
    "libxcb-xkb.so.1": ("libxcb-xkb1", "libxcb", "libxcb", "libxcb-xkb1"),
}
# Same family order as the tuples above: the os-release IDs of each family (an "opensuse-leap" ID counts as
# "opensuse"), its installer and the X server of a Wayland desktop (XWayland).
FAMILY_IDS = (("debian", "ubuntu"), ("fedora", "rhel", "centos"), ("arch",), ("opensuse", "suse", "sles"))
INSTALLERS = ("sudo apt install", "sudo dnf install", "sudo pacman -S", "sudo zypper install")
XWAYLAND = ("xwayland", "xorg-x11-server-Xwayland", "xorg-xwayland", "xwayland")


@dataclass(frozen=True)
class DisplayWarning:
    cause: str
    # (PRETTY_NAME, install command); None for a distro family not in the table.
    install: tuple[str, str] | None

    def lines(self):
        lines = [FIRST_LINE, self.cause]
        if self.install:
            lines.append(": ".join(self.install))
        return lines

    def text(self):
        """Terminal and log: no link to click there, so the address goes in full."""
        return "\n".join([*self.lines(), f"Ajuda: {HELP_URL}"])


@dataclass(frozen=True)
class Choice:
    # "xcb", "wayland", None = the user chose (QT_QPA_PLATFORM kept as is), "" = no display at all.
    backend: str | None
    # Shown if Qt does not end on xcb: the expected fallback, or the X server failing after all.
    warning: DisplayWarning | None = None
    error: str = ""


def os_field(os_release, key):
    for line in os_release.splitlines():
        name, _, value = line.partition("=")
        if name.strip() == key:
            return value.strip().strip("\"'")
    return None


def family(os_release):
    """Index in FAMILY_IDS from ID, then ID_LIKE; None for any other distro."""
    ids = " ".join(filter(None, (os_field(os_release, "ID"), os_field(os_release, "ID_LIKE")))).split()
    for item in ids:
        for index, names in enumerate(FAMILY_IDS):
            if item.split("-")[0] in names:
                return index
    return None


def decide(env, os_release, missing, x_server):
    """(environment, /etc/os-release text, X11 libraries that do not load, X server answered) -> Choice."""
    display, wayland = env.get("DISPLAY", ""), env.get("WAYLAND_DISPLAY", "")
    if not display:
        cause = "Servidor X não definido (DISPLAY)"
    elif missing:
        cause = f"{', '.join(missing)} não instalada" + ("s" if len(missing) > 1 else "")
    else:
        cause = f"Servidor X sem resposta (DISPLAY={display})"
    index = family(os_release)
    install = None
    if index is not None:
        if display and missing:
            packages = list(dict.fromkeys(X11_LIBRARIES[lib][index] for lib in missing))
        else:
            packages = [XWAYLAND[index]]
        install = (os_field(os_release, "PRETTY_NAME") or "Linux", f"{INSTALLERS[index]} {' '.join(packages)}")
    warning = DisplayWarning(cause, install)
    if display and not missing and x_server:
        return Choice("xcb", warning)
    if not wayland:
        return Choice("", error=f"Sem X11 e sem Wayland. {cause}; WAYLAND_DISPLAY não definido. Ajuda: {HELP_URL}")
    return Choice("wayland", warning)


def missing_x11_libraries():
    missing = []
    for name in X11_LIBRARIES:
        try:
            ctypes.CDLL(name)
        except OSError:
            missing.append(name)
    return missing


def x_server_answers():
    """xcb_connect on DISPLAY: the X server is there (only called when libxcb loads)."""
    xcb = ctypes.CDLL("libxcb.so.1")
    xcb.xcb_connect.restype = ctypes.c_void_p
    xcb.xcb_connection_has_error.argtypes = [ctypes.c_void_p]
    xcb.xcb_disconnect.argtypes = [ctypes.c_void_p]
    connection = xcb.xcb_connect(None, None)
    try:
        return xcb.xcb_connection_has_error(connection) == 0
    finally:
        xcb.xcb_disconnect(connection)


def read_os_release():
    for path in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            return Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return ""


def choose():
    """Decision for this Linux machine; sets QT_QPA_PLATFORM when the user did not."""
    env = dict(os.environ)
    # The user's choice is kept without probing X (a dead remote DISPLAY could block the start).
    if "QT_QPA_PLATFORM" in env:
        return Choice(None)
    missing = missing_x11_libraries() if env.get("DISPLAY") else []
    answers = bool(env.get("DISPLAY")) and not missing and x_server_answers()
    choice = decide(env, read_os_release(), missing, answers)
    if choice.backend:
        # X11 known to fail: Wayland first, so Qt does not print its own xcb errors (e.g. "xcb-cursor0 is needed"
        # with no DISPLAY at all) next to the warning; xcb stays as the reserve.
        os.environ["QT_QPA_PLATFORM"] = PLATFORMS if choice.backend == "xcb" else WAYLAND_FIRST
    return choice


def preview_warning(os_release=None):
    """The warning as shown without DISPLAY, for PREVIEW_VAR."""
    return decide({"WAYLAND_DISPLAY": "wayland-0"}, read_os_release() if os_release is None else os_release, [], False).warning
