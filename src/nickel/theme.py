from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication, QMenu, QProxyStyle, QStyle, QStyleOption, QWidget

from nickel.typography import BODY_FONT_FAMILIES


class MaterialStyle(QProxyStyle):
    """Provide native widget behavior for Nickel's Material styling."""

    def polish(
        self, target: QApplication | QWidget | QPalette | Qt.GlobalColor | QColor, /
    ) -> None:
        super().polish(target)
        if isinstance(target, QMenu):
            target.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            target.setWindowFlag(Qt.WindowType.FramelessWindowHint)
            target.setWindowFlag(Qt.WindowType.NoDropShadowWindowHint)

    def pixelMetric(  # noqa: N802
        self, metric: QStyle.PixelMetric, option: QStyleOption | None = None,
        widget: QWidget | None = None,
    ) -> int:
        if metric == QStyle.PixelMetric.PM_ToolBarExtensionExtent:
            return 36
        return super().pixelMetric(metric, option, widget)


def _blend(base: str, tint: str, amount: float) -> str:
    first, second = QColor(base), QColor(tint)
    return QColor(*(
        round(a + (b - a) * amount)
        for a, b in zip(
            (first.red(), first.green(), first.blue()),
            (second.red(), second.green(), second.blue()), strict=True,
        )
    )).name()


@dataclass(frozen=True, slots=True)
class Theme:
    key: str
    label: str
    dark: bool
    window: str
    surface: str
    elevated: str
    editor: str
    text: str
    muted: str
    border: str
    accent: str
    accent_hover: str
    selection: str
    selected_text: str

    @property
    def primary_container(self) -> str:
        return _blend(self.surface, self.accent, 0.24 if self.dark else 0.16)

    @property
    def surface_container(self) -> str:
        return _blend(self.window, self.accent, 0.07 if self.dark else 0.05)

    @property
    def surface_container_high(self) -> str:
        return _blend(self.window, self.accent, 0.12 if self.dark else 0.09)

    @property
    def on_primary(self) -> str:
        # Pick the higher-contrast foreground for every bundled accent.
        accent = QColor(self.accent)
        channels = [value / 255 for value in (accent.red(), accent.green(), accent.blue())]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                  for value in channels]
        luminance = sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))
        return "#ffffff" if luminance < 0.179 else "#141218"

    @property
    def code_background(self) -> QColor:
        if self.dark:
            return QColor(192, 192, 192, 28)
        return QColor(64, 64, 64, 20)


THEMES: dict[str, Theme] = {
    "light": Theme(
        "light",
        "Nickel Light",
        False,
        "#f8f5fc",
        "#f0eaf5",
        "#fffbff",
        "#fffbff",
        "#211c2b",
        "#655d70",
        "#d8d0e2",
        "#6750a4",
        "#59438f",
        "#e8def8",
        "#291d41",
    ),
    "catppuccin-latte": Theme(
        key="catppuccin-latte",
        label="Catppuccin Latte",
        dark=False,
        window="#e6e9ef",
        surface="#dce0e8",
        elevated="#eff1f5",
        editor="#eff1f5",
        text="#4c4f69",
        muted="#5c5f77",
        border="#bcc0cc",
        accent="#8839ef",
        accent_hover="#1e66f5",
        selection="#ccd0da",
        selected_text="#4c4f69",
    ),
    "solarized-light": Theme(
        key="solarized-light",
        label="Solarized Light",
        dark=False,
        window="#eee8d5",
        surface="#eee8d5",
        elevated="#fdf6e3",
        editor="#fdf6e3",
        text="#073642",
        muted="#586e75",
        border="#93a1a1",
        accent="#268bd2",
        accent_hover="#6c71c4",
        selection="#eee8d5",
        selected_text="#073642",
    ),
    "gruvbox-light": Theme(
        key="gruvbox-light",
        label="Gruvbox Light",
        dark=False,
        window="#f2e5bc",
        surface="#ebdbb2",
        elevated="#fbf1c7",
        editor="#fbf1c7",
        text="#3c3836",
        muted="#665c54",
        border="#bdae93",
        accent="#9d0006",
        accent_hover="#af3a03",
        selection="#d5c4a1",
        selected_text="#3c3836",
    ),
    "dark": Theme(
        "dark",
        "Nickel Dark",
        True,
        "#141218",
        "#211e27",
        "#302b38",
        "#1c1922",
        "#e9e0f0",
        "#c2b8ce",
        "#494252",
        "#d0bcff",
        "#dfceff",
        "#4f3e6b",
        "#f1e8ff",
    ),
    "tokyo-night": Theme(
        "tokyo-night",
        "Tokyo Night",
        True,
        "#1a1b26",
        "#1f2335",
        "#24283b",
        "#16161e",
        "#c0caf5",
        "#a9b1d6",
        "#3b4261",
        "#7aa2f7",
        "#89b4fa",
        "#33467c",
        "#f1f5ff",
    ),
    "catppuccin": Theme(
        "catppuccin",
        "Catppuccin Mocha",
        True,
        "#1e1e2e",
        "#181825",
        "#313244",
        "#11111b",
        "#cdd6f4",
        "#a6adc8",
        "#45475a",
        "#cba6f7",
        "#d7b9ff",
        "#45475a",
        "#f5e0ff",
    ),
    "everforest": Theme(
        "everforest",
        "Everforest Dark",
        True,
        "#2d353b",
        "#343f44",
        "#3d484d",
        "#272e33",
        "#d3c6aa",
        "#9da9a0",
        "#475258",
        "#a7c080",
        "#b6cf8e",
        "#4f5b58",
        "#f3f0df",
    ),
    "nord": Theme(
        "nord",
        "Nord",
        True,
        "#2e3440",
        "#3b4252",
        "#434c5e",
        "#292e39",
        "#eceff4",
        "#d8dee9",
        "#4c566a",
        "#88c0d0",
        "#8fbcbb",
        "#4c566a",
        "#ffffff",
    ),
    "gruvbox": Theme(
        "gruvbox",
        "Gruvbox Dark",
        True,
        "#282828",
        "#32302f",
        "#3c3836",
        "#1d2021",
        "#ebdbb2",
        "#bdae93",
        "#504945",
        "#d79921",
        "#fabd2f",
        "#665c54",
        "#1d2021",
    ),
    "equilibrium": Theme(
        "equilibrium",
        "Equilibrium",
        True,
        "#111318",
        "#181c25",
        "#222630",
        "#0c0e12",
        "#afaba2",
        "#817f78",
        "#303540",
        "#6a9ef2",
        "#82adf5",
        "#283b5d",
        "#f4f2ec",
    ),
    "solarized": Theme(
        "solarized",
        "Solarized Dark",
        True,
        "#002b36",
        "#073642",
        "#0b414d",
        "#00252e",
        "#93a1a1",
        "#839496",
        "#1b5662",
        "#268bd2",
        "#2aa198",
        "#16536d",
        "#fdf6e3",
    ),
    "adapta": Theme(
        "adapta",
        "Adapta Nokto",
        True,
        "#263238",
        "#2f3c43",
        "#37474f",
        "#202a2f",
        "#eceff1",
        "#b0bec5",
        "#455a64",
        "#00bcd4",
        "#26c6da",
        "#156a78",
        "#ffffff",
    ),
}

THEME_CHOICES: tuple[tuple[str, str], ...] = (
    ("system", "Follow system"),
    ("light", THEMES["light"].label),
    ("catppuccin-latte", THEMES["catppuccin-latte"].label),
    ("solarized-light", THEMES["solarized-light"].label),
    ("gruvbox-light", THEMES["gruvbox-light"].label),
    ("dark", THEMES["dark"].label),
    ("tokyo-night", THEMES["tokyo-night"].label),
    ("catppuccin", THEMES["catppuccin"].label),
    ("everforest", THEMES["everforest"].label),
    ("nord", THEMES["nord"].label),
    ("gruvbox", THEMES["gruvbox"].label),
    ("equilibrium", THEMES["equilibrium"].label),
    ("solarized", THEMES["solarized"].label),
    ("adapta", THEMES["adapta"].label),
)


def system_prefers_dark(app: QApplication) -> bool:
    try:
        return app.styleHints().colorScheme() == Qt.ColorScheme.Dark
    except AttributeError:
        return False


def resolve_theme(app: QApplication, preference: str) -> Theme:
    if preference == "system":
        preference = "dark" if system_prefers_dark(app) else "light"
    return THEMES.get(preference, THEMES["light"])


def _build_palette(theme: Theme) -> QPalette:
    palette = QPalette()
    colors = {
        QPalette.ColorRole.Window: theme.window,
        QPalette.ColorRole.WindowText: theme.text,
        QPalette.ColorRole.Base: theme.editor,
        QPalette.ColorRole.AlternateBase: theme.surface,
        QPalette.ColorRole.ToolTipBase: theme.elevated,
        QPalette.ColorRole.ToolTipText: theme.text,
        QPalette.ColorRole.Text: theme.text,
        QPalette.ColorRole.Button: theme.surface,
        QPalette.ColorRole.ButtonText: theme.text,
        QPalette.ColorRole.BrightText: theme.on_primary,
        QPalette.ColorRole.Link: theme.accent,
        QPalette.ColorRole.Highlight: theme.selection,
        QPalette.ColorRole.HighlightedText: theme.selected_text,
        QPalette.ColorRole.PlaceholderText: theme.muted,
    }
    for role, color in colors.items():
        palette.setColor(role, QColor(color))
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor(theme.muted))
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.ButtonText,
        QColor(theme.muted),
    )
    return palette


def _with_opacity(color: str, opacity: float) -> str:
    opacity = max(0.0, min(1.0, opacity))
    if opacity >= 0.999:
        return color
    value = QColor(color)
    return f"rgba({value.red()}, {value.green()}, {value.blue()}, {round(opacity * 255)})"


def _build_stylesheet(
    theme: Theme, background_opacity: float = 1.0,
    *, interface_font_size: int = 10, editor_font_size: float = 12,
) -> str:
    window_background = _with_opacity(theme.window, background_opacity)
    container = _with_opacity(theme.surface_container, background_opacity)
    container_high = _with_opacity(theme.surface_container_high, background_opacity)
    toolbar_hover = _blend(theme.surface_container_high, theme.accent, 0.16)
    editor_background = _with_opacity(theme.editor, background_opacity)
    body_font_stack = ", ".join(f'"{family}"' for family in BODY_FONT_FAMILIES)
    chevron = (Path(__file__).with_name("assets") / "chevron-down.svg").as_posix()
    return f"""
QWidget {{
    color: {theme.text};
    font-family: {body_font_stack};
    font-size: {interface_font_size}pt;
}}
QMainWindow {{ background: transparent; }}
QMainWindow::separator {{ background: {window_background}; width: 8px; height: 8px; }}
QDialog {{ background: {theme.window}; }}
QWidget#editorShell {{ background: {window_background}; }}
QWidget#documentHeader {{
    background: {container};
    border-top-left-radius: 24px;
    border-top-right-radius: 24px;
}}
QLabel#documentTitle {{
    font-size: {interface_font_size + 10}pt;
    font-weight: 600;
}}
QLabel#documentState {{ color: {theme.muted}; }}
QLabel#documentState[dirty="true"] {{
    color: {theme.accent};
    font-weight: 600;
}}
QLabel#documentStats {{ color: {theme.muted}; }}
QLabel#documentIcon {{
    background: {theme.primary_container};
    border-radius: 16px;
}}
QMenuBar#documentMenuBar {{
    background: {window_background};
    border: 0;
    spacing: 5px;
    padding: 8px 12px;
}}
QMenuBar#documentMenuBar::item {{
    background: {container};
    color: {theme.text};
    border-radius: 14px;
    font-weight: 600;
    padding: 7px 14px;
}}
QMenuBar#documentMenuBar::item:selected {{
    background: {container_high};
}}
QMenuBar#documentMenuBar::item:pressed {{
    background: {theme.primary_container};
    border-radius: 10px;
}}
QMenu {{
    background: {theme.elevated};
    border: 1px solid {theme.border};
    border-radius: 20px;
    padding: 8px;
}}
QMenu::item {{
    background: transparent;
    border-radius: 12px;
    padding: 9px 36px 9px 16px;
}}
QMenu::item:selected {{ background: {theme.primary_container}; }}
QMenu::item:checked {{ font-weight: 600; }}
QMenu::item:disabled {{ color: {theme.muted}; }}
QMenu::separator {{ background: {theme.border}; height: 1px; margin: 5px 10px; }}
QToolBar#navigationRail {{
    background: {container};
    border: 0;
    spacing: 4px;
    padding: 10px 4px;
}}
QWidget#railContent {{ background: transparent; }}
QToolButton#newDocumentFab {{
    background: {theme.primary_container};
    border: 1px solid transparent;
    border-radius: 18px;
    padding: 0;
}}
QToolButton#newDocumentFab:focus {{ border-color: {theme.accent}; }}
QToolButton#newDocumentFab:hover {{ background: {theme.selection}; border-radius: 16px; }}
QToolButton#newDocumentFab:pressed {{ background: {container_high}; border-radius: 28px; }}
QToolBar#formattingToolbar {{
    background: {container_high};
    border: 0;
    border-bottom-left-radius: 24px;
    border-bottom-right-radius: 24px;
    spacing: 3px;
    padding: 6px 10px;
}}
QToolBar::separator {{ background: {theme.border}; width: 1px; margin: 10px 7px; }}
QToolButton {{
    background: transparent;
    border: 1px solid transparent;
    border-radius: 16px;
    padding: 9px;
}}
QToolButton:hover {{ background: {container_high}; }}
QToolButton:focus {{ border: 1px solid {theme.accent}; }}
QToolButton:pressed {{ background: {theme.primary_container}; border-radius: 12px; }}
QToolButton:checked {{ background: {theme.primary_container}; color: {theme.text}; }}
QToolButton[tonal="true"] {{ background: {container_high}; }}
QToolButton[tonal="true"]:hover {{ background: {theme.primary_container}; }}
QToolButton:disabled, QPushButton:disabled {{ color: {theme.muted}; }}
QToolButton[popupMode="2"] {{ padding-right: 24px; }}
QToolButton#headingButton {{
    background: {theme.elevated};
    border-radius: 16px;
    padding-left: 12px;
    padding-right: 24px;
}}
QToolButton#qt_toolbar_ext_button {{
    background: {container_high}; border-radius: 12px;
    padding: 4px; border: 0; min-width: 24px; min-height: 24px;
}}
QToolBar#formattingToolbar QToolButton:enabled:hover {{ background: {toolbar_hover}; }}
QToolBar#formattingToolbar QToolButton:enabled:checked:hover {{ background: {theme.selection}; }}
QToolBar#formattingToolbar QToolButton:enabled:pressed {{ background: {theme.primary_container}; }}
QToolButton::menu-indicator, QPushButton::menu-indicator {{
    image: url("{chevron}");
    width: 12px;
    height: 12px;
    subcontrol-position: right center;
    right: 9px;
}}
QPushButton {{
    background: {container_high};
    border: 1px solid transparent;
    border-radius: 20px;
    padding: 10px 18px;
    font-weight: 600;
}}
QPushButton:hover {{ background: {theme.primary_container}; }}
QPushButton:focus {{ border-color: {theme.accent}; }}
QPushButton:pressed {{ background: {theme.selection}; border-radius: 14px; }}
QPushButton#saveButton {{
    background: {theme.accent};
    color: {theme.on_primary};
    border-radius: 22px;
    padding: 12px 24px;
}}
QPushButton#saveButton:hover {{ background: {theme.accent_hover}; }}
QPushButton#saveButton:pressed {{ border-radius: 14px; }}
QPushButton#exportButton {{
    background: {theme.primary_container};
    border: 1px solid transparent;
    padding-right: 28px;
    border-radius: 20px;
}}
QPushButton#exportButton[compact="true"], QPushButton#saveButton[compact="true"] {{
    padding: 10px;
    border-radius: 14px;
}}
QPushButton#exportButton[compact="true"]::menu-indicator {{ image: none; width: 0; }}
QTextEdit#editor {{
    background: {editor_background};
    color: {theme.text};
    border: 1px solid {theme.border};
    border-radius: 28px;
    padding: 28px 32px;
    font-size: {editor_font_size}pt;
    selection-background-color: {theme.selection};
    selection-color: {theme.selected_text};
}}
QTextEdit#editor:focus {{
    border-color: {theme.border};
}}
QWidget#findBar, QWidget#alternativesBar {{
    background: {container};
    border: 0;
    border-radius: 22px;
}}
QLabel#currentAlternative {{ color: {theme.accent}; font-weight: 600; }}
QPushButton#chooseAlternativeButton {{
    background: {theme.primary_container}; padding-right: 30px;
}}
QLineEdit, QSpinBox, QComboBox {{
    background: {container};
    border: 1px solid {theme.border};
    border-radius: 14px;
    padding: 10px 14px;
    selection-background-color: {theme.selection};
    selection-color: {theme.selected_text};
}}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {theme.accent}; }}
QLineEdit#findInput {{ background: {theme.editor}; border-color: transparent; }}
QLineEdit#findInput:focus {{ border-color: {theme.accent}; }}
QComboBox {{ padding-right: 32px; }}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 28px;
    border: 0;
    background: transparent;
}}
QComboBox::down-arrow {{ image: url("{chevron}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{
    background: {theme.elevated};
    border: 1px solid {theme.border};
    selection-background-color: {theme.primary_container};
    selection-color: {theme.text};
    padding: 6px;
}}
QStatusBar {{
    background: {window_background};
    color: {theme.muted};
    border: 0;
    padding: 4px 18px;
}}
QStatusBar::item {{ border: 0; }}
QWidget#zoomControl {{ background: {container}; border-radius: 20px; }}
QToolButton#zoomValue {{
    color: {theme.accent};
    font-weight: 600;
    min-width: {round(interface_font_size * 3.6)}px;
}}
QLabel#findCount {{ color: {theme.muted}; }}
QDockWidget#outlineDock {{ background: {window_background}; color: {theme.muted}; border: 0; }}
QWidget#outlineBackdrop {{ background: {window_background}; }}
QWidget#outlinePanel {{ background: {container}; border-radius: 24px; }}
QLabel#outlineTitle {{ font-size: {interface_font_size + 6}pt; font-weight: 600; }}
QLabel#outlineHint {{ color: {theme.muted}; }}
QTreeWidget#outlineTree {{ background: transparent; border: 0; outline: 0; }}
QTreeWidget#outlineTree::item {{ padding: 10px 8px; border-radius: 12px; }}
QTreeWidget#outlineTree::item:hover {{ background: {container_high}; }}
QTreeWidget#outlineTree::item:selected {{
    background: {theme.primary_container}; color: {theme.text};
}}
QTreeWidget#outlineTree::item:focus {{ border: 1px solid {theme.accent}; }}
QScrollArea#appearanceScroll, QWidget#appearanceContent {{ background: transparent; border: 0; }}
QFrame#appearanceSection {{
    background: {container};
    border: 0;
    border-radius: 24px;
}}
QLabel#appearanceTitle {{ font-size: {interface_font_size + 14}pt; font-weight: 600; }}
QLabel#appearanceSectionTitle {{ font-size: {interface_font_size + 2}pt; font-weight: 600; }}
QLabel#appearanceHint {{ color: {theme.muted}; }}
QFrame#typePreview {{ background: {theme.editor}; border-radius: 18px; }}
QLabel#previewEyebrow {{ color: {theme.accent}; font-weight: 600; }}
QDialog#appearanceDialog QSpinBox, QDialog#appearanceDialog QComboBox {{
    background: {theme.editor};
}}
QDialog#appearanceDialog QToolButton {{
    background: {theme.primary_container}; border-radius: 16px;
}}
QDialog#appearanceDialog QToolButton:hover {{ background: {theme.selection}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 14px 2px; }}
QScrollBar::handle:vertical {{ background: {theme.border}; border-radius: 3px; min-height: 36px; }}
QScrollBar::handle:vertical:hover {{ background: {theme.muted}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical,
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
    background: transparent; border: 0;
}}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px 14px; }}
QScrollBar::handle:horizontal {{ background: {theme.border}; border-radius: 3px; min-width: 36px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal,
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
    background: transparent; border: 0;
}}
QToolTip {{
    background: {theme.elevated};
    color: {theme.text};
    border: 1px solid {theme.border};
    border-radius: 8px;
    padding: 8px 12px;
}}
"""


def apply_theme(
    app: QApplication, preference: str, background_opacity: float = 1.0,
    *, interface_font_size: int = 10, editor_font_size: float = 12,
) -> str:
    if not app.property("nickelMaterialStyle"):
        app.setStyle(MaterialStyle())
        app.setProperty("nickelMaterialStyle", True)
    theme = resolve_theme(app, preference)
    font = QFont(app.font())
    font.setFamilies(list(BODY_FONT_FAMILIES))
    font.setPointSize(interface_font_size)
    font.setFixedPitch(False)
    app.setFont(font)
    app.setPalette(_build_palette(theme))
    apply_theme_stylesheet(
        app, theme, background_opacity,
        interface_font_size=interface_font_size, editor_font_size=editor_font_size,
    )
    return theme.key


def apply_theme_stylesheet(
    app: QApplication, theme: Theme, background_opacity: float = 1.0,
    *, interface_font_size: int = 10, editor_font_size: float = 12,
) -> None:
    app.setStyleSheet(_build_stylesheet(
        theme, background_opacity,
        interface_font_size=interface_font_size, editor_font_size=editor_font_size,
    ))
