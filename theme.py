"""Themes of Configurações > Tema, as the Rust app (theme.rs): the same 7 themes in the same order, the role names of
its Palette and its colors (Rust is the source of truth). The theme on screen is global, as the Rust palette(): the
whole app takes style.qss filled from it, and what Qt does not style reads palette() when it paints."""

from pathlib import Path
from string import Template


def _mix(fg, bg, alpha):
    """`fg` over `bg` with `alpha` of 255 (theme.rs mix)."""
    fg, bg = int(fg[1:], 16), int(bg[1:], 16)
    channels = (((fg >> s & 0xFF) * alpha + (bg >> s & 0xFF) * (255 - alpha)) // 255 for s in (16, 8, 0))
    return "#" + "".join(f"{c:02x}" for c in channels)


def _dark_family(**roles):
    """The dark base of style.qss under a theme's own colors (theme.rs dark_family)."""
    bg = roles["bg"]
    base = {"field_ro": roles["field"], "focus": "#6a737b", "menu": bg, "dialog": bg, "grid": _mix(roles["text"], bg, 40)}
    return base | roles


# key kept in the settings file: (name in the menu, palette), in the order of the menu.
THEMES = {
    "gruvbox": ("Gruvbox", _dark_family(
        bg="#282828", text="#fbf1c7", muted="#bdae93", line="#665c54",
        field="#1d2021", field_border="#928374", button="#3c3836", button_border="#665c54", hover="#504945",
        table="#1d2021", table_alt="#282828", header="#3c3836", header_text="#fbf1c7",
        selected="#504945", selected_text="#fabd2f", found="#fabd2f",
        primary="#458588", on_primary="#fbf1c7", ok="#b8bb26", bad="#fb5a45", error="#fb5a45", point="#83a598",
        accent="#fe8019", accent_hover="#fabd2f",
    )),
    "dark": ("Escuro", _dark_family(
        bg="#202224", text="#f1f3f5", muted="#b8c0c7", line="#4c535a",
        field="#16181a", field_border="#4b5158", button="#4d5358", button_border="#626970", hover="#5c646b",
        table="#151719", table_alt="#1b1e20", header="#2f3438", header_text="#f1f3f5",
        selected="#005f88", selected_text="#ffffff", found="#9cc1ff",
        primary="#3d6fd1", on_primary="#ffffff", ok="#8fcf9f", bad="#f08a8a", error="#f08a8a", point="#9cc1ff",
        accent="#7aa2f7", accent_hover="#9cc1ff",
    )),
    "light": ("Claro", _dark_family(
        bg="#f2f3f7", text="#1f2a32", muted="#5b6773", line="#a9b2bd",
        field="#ffffff", field_border="#9ca6b2", button="#edf2f7", button_border="#9ca6b2", hover="#e3e9f0",
        table="#f7f8fa", table_alt="#eceff4", header="#e5eaf2", header_text="#1f2a32",
        selected="#a0b7d6", selected_text="#1f2a32", found="#2563eb",
        primary="#2563eb", on_primary="#ffffff", ok="#2e6b3f", bad="#8f2d2d", error="#b91c1c", point="#1e3a8a",
        accent="#2563eb", accent_hover="#3b82f6",
    )),
    "gray": ("Cinza", _dark_family(
        bg="#d8dce0", text="#242c33", muted="#4a535c", line="#8f969f",
        field="#ffffff", field_border="#8f969f", button="#f0f2f5", button_border="#8f969f", hover="#dfe3e8",
        table="#f5f6f8", table_alt="#edf0f3", header="#d2d8de", header_text="#20252b",
        selected="#8d99aa", selected_text="#20252b", found="#2563eb",
        primary="#4b6f8f", on_primary="#ffffff", ok="#2e6b3f", bad="#8f2d2d", error="#b91c1c", point="#2d4a63",
        accent="#2d4a63", accent_hover="#4b6f8f",
    )),
    "blue": ("Azul", _dark_family(
        bg="#12324f", text="#ecf4ff", muted="#c3d7ea", line="#4d7190",
        field="#163f5f", field_border="#86aeca", button="#2f6891", button_border="#4e7ca4", hover="#3e84ad",
        table="#163f5f", table_alt="#194b75", header="#275f87", header_text="#ecf4ff",
        selected="#2f6891", selected_text="#ecf4ff", found="#fabd2f",
        primary="#3e84ad", on_primary="#ffffff", ok="#9fdcae", bad="#ffb0a8", error="#ffb0a8", point="#cfe6ff",
        accent="#5fa8ff", accent_hover="#8fc2ff",
    )),
    "dracula": ("Dracula", _dark_family(
        bg="#282a36", text="#f8f8f2", muted="#c0c4d6", line="#6272a4",
        field="#191a21", field_border="#6272a4", button="#44475a", button_border="#6272a4", hover="#6272a4",
        table="#191a21", table_alt="#21222c", header="#343746", header_text="#f8f8f2",
        selected="#44475a", selected_text="#f1fa8c", found="#f1fa8c",
        primary="#6272a4", on_primary="#f8f8f2", ok="#50fa7b", bad="#ff5555", error="#ff5555", point="#8be9fd",
        accent="#bd93f9", accent_hover="#ff79c6",
    )),
    # The look of the Rust app 1.0.0: white menu bar, fields, buttons, tables and windows on a light gray window.
    "rust": ("Rust", {
        "bg": "#f2f3f7", "text": "#1f2a32", "muted": "#5b6773", "line": "#a9b2bd",
        "field": "#ffffff", "field_ro": "#f6f7f9", "field_border": "#b8c0cc", "focus": "#2563eb",
        "button": "#ffffff", "button_border": "#a9b2bd", "hover": "#e8edf3",
        "table": "#ffffff", "table_alt": "#ffffff", "header": "#e8edf3", "header_text": "#1f2a32",
        "selected": "#dbe4f0", "selected_text": "#1f2a32", "found": "#2563eb", "menu": "#ffffff", "dialog": "#ffffff",
        "primary": "#2563eb", "on_primary": "#ffffff", "ok": "#2e6b3f", "bad": "#8f2d2d", "error": "#b91c1c",
        "point": "#1e3a8a", "grid": "#e3e8ef", "accent": "#2563eb", "accent_hover": "#3b82f6",
    }),
}  # fmt: skip
# Theme of a first run (or of an unknown saved value), the same in every app: the light theme of the Rust app.
DEFAULT = "rust"
STYLE_PATH = Path(__file__).with_name("style.qss")
_current = DEFAULT


def current():
    """Key of the theme on screen."""
    return _current


def palette():
    return THEMES[_current][1]


def choose(key):
    """Show theme `key` (an unknown one: the default); saving it is the caller's job, only for a user's choice."""
    global _current
    _current = key if key in THEMES else DEFAULT


def style_sheet():
    """The app's style sheet in the colors of the theme on screen."""
    # Read here, not at import: a missing or broken style.qss then reaches the error log hook of main().
    return Template(STYLE_PATH.read_text(encoding="utf-8")).substitute(palette())
