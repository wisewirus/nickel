from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QSettings, Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from nickel import __version__
from nickel.main_window import MainWindow
from nickel.typography import (
    BODY_FONT_FAMILIES,
    BODY_FONT_FAMILY,
    BUNDLED_FONT_FILES,
)


def _load_bundled_fonts() -> str:
    assets = Path(__file__).with_name("assets")
    for filename in BUNDLED_FONT_FILES:
        path = assets / filename
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    return (
        BODY_FONT_FAMILY
        if BODY_FONT_FAMILY in QFontDatabase.families()
        else "Sans Serif"
    )


def _migrate_legacy_settings(settings: QSettings, legacy: QSettings) -> None:
    """Import WType preferences on the first Nickel launch only."""
    if settings.allKeys():
        return
    for key in legacy.allKeys():
        settings.setValue(key, legacy.value(key))
    settings.sync()


def main(argv: list[str] | None = None) -> int:
    arguments = list(sys.argv if argv is None else argv)
    QCoreApplication.setOrganizationName("Nickel")
    QCoreApplication.setOrganizationDomain("nickel.local")
    QCoreApplication.setApplicationName("Nickel")
    QCoreApplication.setApplicationVersion(__version__)

    app = QApplication(arguments)
    app.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, False)
    app.setApplicationDisplayName("Nickel")
    app.setDesktopFileName("nickel")
    legacy_organization = "wtype.local" if sys.platform == "darwin" else "WType"
    _migrate_legacy_settings(QSettings(), QSettings(legacy_organization, "WType"))
    application_font = QFont(_load_bundled_fonts(), 10)
    application_font.setFamilies(list(BODY_FONT_FAMILIES))
    application_font.setFixedPitch(False)
    app.setFont(application_font)

    initial_path = None
    if len(arguments) > 1 and not arguments[1].startswith("-"):
        initial_path = Path(arguments[1])
    window = MainWindow(initial_path)
    window.show()
    return app.exec()
