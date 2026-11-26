"""REGRA_X11.md decision: (environment, os-release, X11 libraries missing, X server answered) -> backend and text."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from display_mode import HELP_URL, decide, preview_warning

WSL = {"DISPLAY": ":0", "WAYLAND_DISPLAY": "wayland-0"}
NO_X = {"WAYLAND_DISPLAY": "wayland-0"}
DEBIAN = 'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nNAME="Debian GNU/Linux"\nID=debian\n'


def test_x11_first_when_it_works_and_no_warning_shown():
    choice = decide(WSL, DEBIAN, [], True)
    assert (choice.backend, choice.error) == ("xcb", "")


def test_no_display_falls_back_to_wayland_with_the_three_lines():
    choice = decide(NO_X, DEBIAN, [], False)
    assert choice.backend == "wayland"
    assert choice.warning.lines() == [
        "X11 indisponível; usando Wayland.",
        "Servidor X não definido (DISPLAY)",
        "Debian GNU/Linux 13 (trixie): sudo apt install xwayland",
    ]
    assert choice.warning.text().endswith(f"\nAjuda: {HELP_URL}")
    assert HELP_URL.endswith("NMR5_RTU_BitByte_Python#linux-x11-e-wayland")


def test_missing_library_is_named_with_the_distro_package():
    cases = {
        DEBIAN: "Debian GNU/Linux 13 (trixie): sudo apt install libxcb-cursor0",
        'PRETTY_NAME="Ubuntu 24.04 LTS"\nID=ubuntu\nID_LIKE=debian': "Ubuntu 24.04 LTS: sudo apt install libxcb-cursor0",
        'PRETTY_NAME="Fedora Linux 43"\nID=fedora': "Fedora Linux 43: sudo dnf install xcb-util-cursor",
        'PRETTY_NAME="Rocky Linux 10"\nID="rocky"\nID_LIKE="rhel centos fedora"': "Rocky Linux 10: sudo dnf install xcb-util-cursor",
        'PRETTY_NAME="Arch Linux"\nID=arch': "Arch Linux: sudo pacman -S xcb-util-cursor",
        'PRETTY_NAME="Manjaro"\nID=manjaro\nID_LIKE=arch': "Manjaro: sudo pacman -S xcb-util-cursor",
        'PRETTY_NAME="openSUSE Tumbleweed"\nID="opensuse-tumbleweed"\nID_LIKE="opensuse suse"': (
            "openSUSE Tumbleweed: sudo zypper install libxcb-cursor0"
        ),
    }
    for os_release, line in cases.items():
        choice = decide(WSL, os_release, ["libxcb-cursor.so.0"], False)
        assert choice.backend == "wayland", os_release
        assert choice.warning.lines()[1:] == ["libxcb-cursor.so.0 não instalada", line], os_release


def test_several_libraries_share_one_package_line():
    choice = decide(WSL, 'PRETTY_NAME="Fedora Linux 43"\nID=fedora', ["libxcb-randr.so.0", "libxcb-shm.so.0"], False)
    assert choice.warning.lines()[1:] == [
        "libxcb-randr.so.0, libxcb-shm.so.0 não instaladas",
        "Fedora Linux 43: sudo dnf install libxcb",
    ]


def test_other_distro_names_what_is_missing_without_a_command():
    choice = decide(NO_X, 'PRETTY_NAME="Void Linux"\nID=void', [], False)
    assert choice.warning.lines() == ["X11 indisponível; usando Wayland.", "Servidor X não definido (DISPLAY)"]


def test_dead_x_server_is_the_cause():
    choice = decide(WSL, DEBIAN, [], False)
    assert (choice.backend, choice.warning.cause) == ("wayland", "Servidor X sem resposta (DISPLAY=:0)")


def test_user_choice_is_kept_without_warning_and_without_probing_x(monkeypatch):
    import display_mode

    def probe():
        raise AssertionError("X probed")

    # A dead remote DISPLAY could block the start: with QT_QPA_PLATFORM set, X is not even probed.
    monkeypatch.setattr(display_mode, "missing_x11_libraries", probe)
    monkeypatch.setattr(display_mode, "x_server_answers", probe)
    monkeypatch.setenv("DISPLAY", "host:0")
    for value in ("wayland", "xcb", "offscreen", ""):
        monkeypatch.setenv("QT_QPA_PLATFORM", value)
        assert display_mode.choose() == display_mode.Choice(None)
        assert display_mode.os.environ["QT_QPA_PLATFORM"] == value


def test_neither_x11_nor_wayland_is_an_error():
    for env, missing in (({}, []), ({"DISPLAY": ":0"}, ["libxcb.so.1"]), ({"DISPLAY": ":0", "WAYLAND_DISPLAY": ""}, [])):
        choice = decide(env, DEBIAN, missing, False)
        assert choice.backend == ""
        assert choice.error.startswith("Sem X11 e sem Wayland. ")
        assert choice.error.endswith(f"Ajuda: {HELP_URL}")


def test_preview_is_the_no_display_warning():
    assert preview_warning(DEBIAN) == decide(NO_X, DEBIAN, [], False).warning


def test_choose_sets_the_platform_list_only_when_the_user_did_not(monkeypatch):
    import display_mode

    monkeypatch.setattr(display_mode, "read_os_release", lambda: DEBIAN)
    monkeypatch.setattr(display_mode, "missing_x11_libraries", list)
    monkeypatch.setattr(display_mode, "x_server_answers", lambda: True)
    for env, expected in (
        (WSL, "xcb;wayland"),
        (NO_X, "wayland;xcb"),
        ({**WSL, "QT_QPA_PLATFORM": "offscreen"}, "offscreen"),
    ):
        for name in ("DISPLAY", "WAYLAND_DISPLAY", "QT_QPA_PLATFORM"):
            monkeypatch.delenv(name, raising=False)
        for name, value in env.items():
            monkeypatch.setenv(name, value)
        display_mode.choose()
        assert display_mode.os.environ["QT_QPA_PLATFORM"] == expected
