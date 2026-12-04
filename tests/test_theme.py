import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from nickel.theme import THEME_CHOICES, THEMES, apply_theme


def test_requested_theme_families_are_available() -> None:
    keys = {key for key, _label in THEME_CHOICES}

    assert {
        "tokyo-night",
        "catppuccin",
        "everforest",
        "nord",
        "gruvbox",
        "equilibrium",
        "solarized",
        "adapta",
    } <= keys


@pytest.mark.parametrize("theme_key", THEMES)
def test_theme_applies_its_palette(qapp, theme_key: str) -> None:  # type: ignore[no-untyped-def]
    assert isinstance(qapp, QApplication)

    effective = apply_theme(qapp, theme_key)

    assert effective == theme_key
    assert THEMES[theme_key].window in qapp.styleSheet()


def test_translucent_theme_uses_google_sans_and_subtle_editor_border(qapp) -> None:  # type: ignore[no-untyped-def]
    apply_theme(qapp, "tokyo-night", 0.72)

    stylesheet = qapp.styleSheet()
    assert 'font-family: "Google Sans 18pt", "Vazirmatn"' in stylesheet
    assert "background: rgba(" in stylesheet
    assert "border-radius: 28px;" in stylesheet
    assert "QTextEdit#editor:focus {\n    border-color: #3b4261;" in stylesheet


def test_code_backgrounds_are_translucent_neutral_grays() -> None:
    for theme in THEMES.values():
        color = theme.code_background
        assert color.red() == color.green() == color.blue()
        assert 0 < color.alpha() < 255


@pytest.mark.parametrize("theme", THEMES.values(), ids=THEMES.keys())
def test_primary_foreground_has_accessible_contrast(theme) -> None:  # type: ignore[no-untyped-def]
    from PySide6.QtGui import QColor

    def luminance(value: str) -> float:
        color = QColor(value)
        components = (color.redF(), color.greenF(), color.blueF())
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
                  for c in components]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))

    foreground, background = sorted((luminance(theme.on_primary), luminance(theme.accent)))
    assert (background + 0.05) / (foreground + 0.05) >= 4.5
