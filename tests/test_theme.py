"""Themes: the 7 palettes of the Rust app (theme.rs), readable in each, and the style sheet they fill."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import theme


def contrast(first, second):
    """WCAG contrast ratio of two "#rrggbb" colors (1 to 21)."""

    def luminance(color):
        channels = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def test_the_seven_themes_of_the_rust_app_fill_the_style_sheet():
    assert [name for name, _ in theme.THEMES.values()] == ["Gruvbox", "Escuro", "Claro", "Cinza", "Azul", "Dracula", "Rust"]
    # Every theme has the 29 roles of the Rust Palette; a few values of theme.rs.
    roles = set(theme.THEMES["rust"][1])
    assert len(roles) == 29 and all(set(palette) == roles for _, palette in theme.THEMES.values())
    rust = theme.THEMES["rust"][1]
    assert (rust["bg"], rust["text"], rust["line"], rust["selected"], rust["grid"]) == (
        "#f2f3f7", "#1f2a32", "#a9b2bd", "#dbe4f0", "#e3e8ef",
    )  # fmt: skip
    assert theme.THEMES["gruvbox"][1]["primary"] == "#458588"
    assert theme.THEMES["dracula"][1]["selected_text"] == "#f1fa8c"
    assert theme._mix("#ffffff", "#000000", 255) == "#ffffff" and theme._mix("#ffffff", "#000000", 0) == "#000000"
    for key in theme.THEMES:
        theme.choose(key)
        assert theme.current() == key and "$" not in theme.style_sheet()
    # Owner rule: the accent color only on the theme square, never as a highlight anywhere else.
    rules = theme.STYLE_PATH.read_text(encoding="utf-8").split("}")
    accented = [rule.split("{")[0].strip() for rule in rules if "$accent" in rule]
    assert accented and all(selector.endswith(("#themeCycleButton", "#themeCycleButton:hover")) for selector in accented)
    # An unknown saved value: the default theme, the Rust app's light one in every app.
    theme.choose("no-such-theme")
    assert theme.current() == theme.DEFAULT == "rust"


def test_readable_texts_in_every_theme():
    for key, (_name, p) in theme.THEMES.items():
        for role in ("text", "ok", "bad", "error", "muted"):
            assert contrast(p[role], p["bg"]) >= 4.5, (key, role)
        assert contrast(p["on_primary"], p["primary"]) >= 3, key
        # Links (Sobre, the Linux notice) are text in the accent color on the window.
        assert contrast(p["accent"], p["dialog"]) >= 4.5, (key, "links")
        # The selected cell and the selected text of a field are readable.
        assert contrast(p["selected_text"], p["selected"]) >= 4.5, (key, "selected")
        assert contrast(p["text"], p["selected"]) >= 4.5, (key, "field selection")
        # A cell "Ir" found differs from the others by its text alone, readable on both row colors.
        assert p["found"] != p["text"], key
        for row in (p["table"], p["table_alt"]):
            assert contrast(p["found"], row) >= 3, (key, row)
