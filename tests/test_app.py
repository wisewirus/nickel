from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QFontDatabase

from nickel.app import _load_bundled_fonts, _migrate_legacy_settings


def test_bundled_fonts_are_loadable(qapp) -> None:  # type: ignore[no-untyped-def]
    assets = Path(__file__).parents[1] / "src" / "nickel" / "assets"

    assert (assets / "GoogleSans-Regular.ttf").is_file()
    assert (assets / "GoogleSans-SemiBold.ttf").is_file()
    assert (assets / "GoogleSans-Bold.ttf").is_file()
    assert (assets / "OFL-GoogleSans.txt").is_file()
    assert (assets / "CascadiaMono-Regular.ttf").is_file()
    assert (assets / "OFL-Cascadia.txt").is_file()
    assert (assets / "Vazirmatn-Regular.ttf").is_file()
    assert (assets / "OFL-Vazirmatn.txt").is_file()
    assert _load_bundled_fonts() == "Google Sans 18pt"
    assert "Google Sans 18pt" in QFontDatabase.families()
    assert "Cascadia Mono" in QFontDatabase.families()
    assert "Vazirmatn" in QFontDatabase.families()
    assert QFontDatabase.WritingSystem.Arabic in QFontDatabase.writingSystems(
        "Vazirmatn"
    )


def test_first_launch_copies_legacy_preferences_without_overwriting_nickel(tmp_path):
    from PySide6.QtCore import QByteArray, QSettings

    legacy = QSettings(str(tmp_path / "wtype.ini"), QSettings.IniFormat)
    current = QSettings(str(tmp_path / "nickel.ini"), QSettings.IniFormat)
    legacy.setValue("appearance/theme", "equilibrium")
    legacy.setValue("appearance/writing_font_size", 16)
    legacy.setValue("window/geometry", QByteArray(b"geometry"))
    _migrate_legacy_settings(current, legacy)
    assert current.value("appearance/theme") == "equilibrium"
    assert current.value("appearance/writing_font_size", type=int) == 16
    assert current.value("window/geometry") == QByteArray(b"geometry")
    current.setValue("appearance/theme", "dark")
    _migrate_legacy_settings(current, legacy)
    assert current.value("appearance/theme") == "dark"
