from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPalette, QPen
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLayout,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from nickel.theme import THEME_CHOICES, Theme, resolve_theme


class ThemeCard(QAbstractButton):
    """A real palette preview, with the same roles used by the editor."""

    def __init__(self, label: str, theme: Theme, parent: QWidget) -> None:
        super().__init__(parent)
        self.theme = theme
        self.setText(label)
        self.setCheckable(True)
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(112, 98 + self.fontMetrics().height())

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(3, 3, self.width() - 6, self.height() - 6)
        theme = self.theme
        selected = self.isChecked() or self.hasFocus()
        painter.setPen(QPen(
            self.palette().color(QPalette.ColorRole.Link) if selected else QColor(theme.border),
            2 if selected else 1,
        ))
        background = theme.surface_container_high if self.underMouse() else theme.window
        painter.setBrush(QColor(background))
        painter.drawRoundedRect(rect, 18, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme.primary_container))
        painter.drawRoundedRect(QRectF(14, 16, 24, 58), 12, 12)
        painter.setBrush(QColor(theme.accent))
        painter.drawRoundedRect(QRectF(19, 23, 14, 14), 7, 7)
        painter.setBrush(QColor(theme.editor))
        painter.drawRoundedRect(QRectF(46, 16, self.width() - 60, 58), 12, 12)
        painter.setBrush(QColor(theme.surface_container_high))
        painter.drawRoundedRect(QRectF(51, 22, self.width() - 70, 10), 5, 5)
        painter.setBrush(QColor(theme.accent))
        painter.drawRoundedRect(QRectF(56, 39, (self.width() - 76) * 0.65, 5), 2, 2)
        painter.setBrush(QColor(theme.border))
        for y, fraction in ((51, 1.0), (58, 0.8), (65, 0.55)):
            painter.drawRoundedRect(QRectF(56, y, (self.width() - 76) * fraction, 3), 1, 1)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(QPalette.ColorRole.WindowText))
        label = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, self.width() - 28
        )
        painter.drawText(self.rect().adjusted(14, 82, -14, -8),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)


class AppearanceDialog(QDialog):
    def __init__(
        self, parent: QWidget, writing_size: int, interface_size: int, theme: str
    ) -> None:
        super().__init__(parent)
        self.setObjectName("appearanceDialog")
        self.setWindowTitle("Appearance")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self._controls: list[QWidget] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)
        title = QLabel("Appearance", self)
        title.setObjectName("appearanceTitle")
        layout.addWidget(title)

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setObjectName("appearanceScroll")
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("appearanceContent")
        sections = QVBoxLayout(content)
        sections.setContentsMargins(0, 0, 8, 0)
        sections.setSpacing(16)
        sections.setSizeConstraint(QLayout.SizeConstraint.SetMinAndMaxSize)

        preview = QFrame(content)
        preview.setObjectName("typePreview")
        preview_layout = QVBoxLayout(preview)
        preview_layout.setContentsMargins(22, 20, 22, 20)
        preview_layout.setSpacing(10)
        eyebrow = QLabel("Writing preview", preview)
        eyebrow.setObjectName("previewEyebrow")
        preview_layout.addWidget(eyebrow)
        self.preview_title = QLabel("A page of notes", preview)
        self.preview_title.setWordWrap(True)
        preview_layout.addWidget(self.preview_title)
        self.preview_body = QLabel("The quick brown fox jumps over the lazy dog.", preview)
        self.preview_body.setWordWrap(True)
        preview_layout.addWidget(self.preview_body)
        self.preview_persian = QLabel("این یک نمونهٔ متن فارسی است.", preview)
        self.preview_persian.setWordWrap(True)
        self.preview_persian.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.preview_persian.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
        )
        preview_layout.addWidget(self.preview_persian)
        sections.addWidget(preview)

        self.writing_size_spin = self._size_input(9, 32, writing_size, "Writing text")
        self.interface_size_spin = self._size_input(9, 20, interface_size, "Interface text")
        sections.addWidget(self._section(
            "&Writing text", "Text in your document.", self.writing_size_spin,
            self._size_row(self.writing_size_spin, "writing"),
        ))
        sections.addWidget(self._section(
            "&Interface text", "Menus, buttons, and controls.", self.interface_size_spin,
            self._size_row(self.interface_size_spin, "interface"),
        ))
        self.theme_combo = QComboBox(self)
        self.theme_combo.setAccessibleName("Theme")
        self.theme_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        for key, label in THEME_CHOICES:
            self.theme_combo.addItem(label, key)
        self.theme_combo.setCurrentIndex(self.theme_combo.findData(theme))
        self._controls.append(self.theme_combo)
        theme_controls = QWidget(self)
        themes_layout = QVBoxLayout(theme_controls)
        themes_layout.setContentsMargins(0, 0, 0, 0)
        themes_layout.setSpacing(12)
        themes_layout.addWidget(self.theme_combo)
        cards_layout = QGridLayout()
        cards_layout.setSpacing(8)
        columns = 3
        for column in range(columns):
            cards_layout.setColumnStretch(column, 1)
        app = QApplication.instance()
        assert isinstance(app, QApplication)
        card_group = QButtonGroup(self)
        self.theme_cards: dict[str, ThemeCard] = {}
        for index, (key, label) in enumerate(THEME_CHOICES):
            card = ThemeCard(label, resolve_theme(app, key), theme_controls)
            card_group.addButton(card, index)
            self.theme_cards[key] = card
            cards_layout.addWidget(card, index // columns, index % columns)
        card_group.idClicked.connect(self.theme_combo.setCurrentIndex)
        themes_layout.addLayout(cards_layout)
        app.styleHints().colorSchemeChanged.connect(self._sync_theme_cards)
        self.theme_combo.currentIndexChanged.connect(self._sync_theme_cards)
        self._sync_theme_cards()
        sections.addWidget(self._section(
            "&Color palette", "Pick a favorite, or follow your system.",
            self.theme_combo, theme_controls,
        ))
        sections.addStretch()
        self.scroll_area.setWidget(content)
        layout.addWidget(self.scroll_area, 1)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        self.reset_button = buttons.addButton(
            "Reset text sizes", QDialogButtonBox.ButtonRole.ResetRole
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh_control_sizes()
        self.resize(540, 760)

    def _sync_theme_cards(self) -> None:
        current = self.theme_cards.get(self.theme_combo.currentData())
        if current is not None:
            current.setChecked(True)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            system = self.theme_cards["system"]
            theme = resolve_theme(app, "system")
            if system.theme != theme:
                system.theme = theme
                system.update()

    def _size_input(self, minimum: int, maximum: int, value: int, name: str) -> QSpinBox:
        spin = QSpinBox(self)
        spin.setRange(minimum, maximum)
        spin.setSuffix(" pt")
        spin.setValue(value)
        spin.setAccessibleName(name)
        spin.setKeyboardTracking(False)
        spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        spin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._controls.append(spin)
        return spin

    def _size_row(self, spin: QSpinBox, name: str) -> QWidget:
        row = QWidget(self)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        for text, step in (("−", -1), ("+", 1)):
            button = QToolButton(row)
            button.setObjectName(f"{name}{'Decrease' if step < 0 else 'Increase'}")
            button.setText(text)
            button.setProperty("nickelIcon", "minus" if step < 0 else "plus")
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
            button.setIconSize(QSize(18, 18))
            button.setAccessibleName(
                f"{'Decrease' if step < 0 else 'Increase'} {name} text size"
            )
            button.setAutoRepeat(True)
            button.clicked.connect(lambda _checked=False, delta=step: spin.stepBy(delta))
            self._controls.append(button)
            layout.addWidget(button)
            if step < 0:
                layout.addWidget(spin, 1)
        return row

    def _section(self, title: str, description: str, buddy: QWidget, control: QWidget) -> QFrame:
        section = QFrame(self)
        section.setObjectName("appearanceSection")
        layout = QVBoxLayout(section)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(10)
        label = QLabel(title, section)
        label.setObjectName("appearanceSectionTitle")
        label.setBuddy(buddy)
        label.setWordWrap(True)
        hint = QLabel(description, section)
        hint.setObjectName("appearanceHint")
        hint.setWordWrap(True)
        layout.addWidget(label)
        layout.addWidget(hint)
        layout.addWidget(control)
        return section

    def refresh_control_sizes(self) -> None:
        size = self.writing_size_spin.value()
        self.preview_title.setStyleSheet(f"font-size: {size + 6}pt; font-weight: 600;")
        for sample in (self.preview_body, self.preview_persian):
            sample.setStyleSheet(f"font-size: {size}pt;")
        self._sync_theme_cards()
        # Explicit minimums keep the editable text area intact as the live UI font changes.
        # Extra content scrolls instead of squeezing the inputs into the available height.
        for control in self._controls:
            control.ensurePolished()
            control.setMinimumSize(control.sizeHint())
            control.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def fit_to_screen(self) -> None:
        screen = self.screen()
        if screen is not None:
            available = screen.availableGeometry()
            self.resize(
                min(max(480, self.width()), available.width() - 48),
                min(max(620, self.height()), available.height() - 64),
            )
