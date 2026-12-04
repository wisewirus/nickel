from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QEvent, QPointF, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import (
    QColor,
    QEnterEvent,
    QFocusEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QPen,
)
from PySide6.QtWidgets import (
    QLabel,
    QSizePolicy,
    QSlider,
    QStyleOptionSlider,
    QToolButton,
    QWidget,
)


class RailButton(QToolButton):
    """Keyboard-accessible rail item with an animated tonal selection pill."""

    def __init__(self, icon_name: str, label: str, parent: QWidget) -> None:
        super().__init__(parent)
        self.setText(label)
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setProperty("nickelIcon", icon_name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self._emphasis = 0.0
        self._hovered = False
        self._compact = False
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(240)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._animate)
        self.toggled.connect(self._update_emphasis)

    def sizeHint(self) -> QSize:  # noqa: N802
        if self._compact:
            return QSize(64, 56)
        return QSize(max(88, self.fontMetrics().horizontalAdvance(self.text()) + 20),
                     max(64, self.fontMetrics().height() + 48))

    def set_compact(self, compact: bool) -> None:
        if self._compact != compact:
            self._compact = compact
            self.updateGeometry()
            self.update()

    def _animate(self, value: object) -> None:
        self._emphasis = float(str(value))
        self.update()

    def _update_emphasis(self) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._emphasis)
        self._animation.setEndValue(1.0 if self.isChecked() else 0.45 if self._hovered else 0.0)
        self._animation.start()

    def enterEvent(self, event: QEnterEvent) -> None:  # noqa: N802
        self._hovered = True
        self._update_emphasis()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        self._update_emphasis()
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        width = 40 + 24 * self._emphasis
        top = (self.height() - 34) / 2 if self._compact else 4
        pill = QRectF((self.width() - width) / 2, top, width, 34)
        color = palette.color(QPalette.ColorRole.Highlight)
        color.setAlphaF(self._emphasis)
        painter.setBrush(color)
        painter.setPen(Qt.PenStyle.NoPen)
        radius = 12 if self.isDown() else 17
        painter.drawRoundedRect(pill, radius, radius)
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(palette.color(QPalette.ColorRole.Link), 1.5))
            painter.drawRoundedRect(pill.adjusted(-2, -2, 2, 2), 19, 19)
        mode = self.icon().Mode.Normal if self.isEnabled() else self.icon().Mode.Disabled
        state = self.icon().State.On if self.isChecked() else self.icon().State.Off
        self.icon().paint(painter, round(self.width() / 2 - 11), round(top + 6), 22, 22,
                          Qt.AlignmentFlag.AlignCenter, mode, state)
        if self._compact:
            return
        painter.setFont(self.font())
        painter.setPen(palette.color(
            QPalette.ColorRole.Link if self.isChecked() else QPalette.ColorRole.WindowText
        ))
        painter.drawText(self.rect().adjusted(4, 42, -4, 0),
                         Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, self.text())


class ElidedLabel(QLabel):
    """Keep the full accessible text while fitting a label into a narrow layout."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.text_padding = 0
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.palette().color(QPalette.ColorRole.WindowText))
        rect = self.contentsRect().adjusted(self.text_padding, 0, -self.text_padding, 0)
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, rect.width())
        painter.drawText(rect, self.alignment(), text)


class SmoothSlider(QSlider):
    """Horizontal slider with direct dragging and an animated, generous hit area."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._hovered = False
        self._emphasis = 0.0
        self._drag_offset = 0.0
        self._drag_x: float | None = None
        self._animation = QVariantAnimation(self)
        self._animation.setDuration(130)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.valueChanged.connect(self._animate)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(160, 28)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(70, 28)

    def _animate(self, value: object) -> None:
        self._emphasis = float(str(value))
        self.update()

    def _update_emphasis(self) -> None:
        self._animation.stop()
        self._animation.setStartValue(self._emphasis)
        self._animation.setEndValue(float(self._hovered or self.hasFocus() or self.isSliderDown()))
        self._animation.start()

    def _upside_down(self) -> bool:
        option = QStyleOptionSlider()
        self.initStyleOption(option)
        return option.upsideDown

    def _thumb_x(self) -> float:
        if self.isSliderDown() and self._drag_x is not None:
            return self._drag_x
        span = max(1, self.maximum() - self.minimum())
        fraction = (self.sliderPosition() - self.minimum()) / span
        if self._upside_down():
            fraction = 1 - fraction
        return 12 + fraction * max(0, self.width() - 24)

    def _move_thumb(self, x: float) -> None:
        span = max(1, self.width() - 24)
        position = max(0.0, min(span, x - self._drag_offset - 12))
        self._drag_x = 12 + position
        fraction = position / span
        if self._upside_down():
            fraction = 1 - fraction
        self.setSliderPosition(round(self.minimum() + fraction * (self.maximum() - self.minimum())))
        self.update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            event.ignore()
            return
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        offset = event.position().x() - self._thumb_x()
        self._drag_offset = offset if abs(offset) <= 10 else 0.0
        self.setSliderDown(True)
        self._move_thumb(event.position().x())
        self._update_emphasis()
        event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if self.isSliderDown():
            self._move_thumb(event.position().x())
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.isSliderDown():
            self._move_thumb(event.position().x())
            self._drag_x = None
            self.setSliderDown(False)
            self._update_emphasis()
            event.accept()
        else:
            event.ignore()

    def enterEvent(self, event: QEnterEvent) -> None:  # noqa: N802
        self._hovered = True
        self._update_emphasis()
        super().enterEvent(event)

    def leaveEvent(self, event: QEvent) -> None:  # noqa: N802
        self._hovered = False
        self._update_emphasis()
        super().leaveEvent(event)

    def focusInEvent(self, event: QFocusEvent) -> None:  # noqa: N802
        self._update_emphasis()
        super().focusInEvent(event)

    def focusOutEvent(self, event: QFocusEvent) -> None:  # noqa: N802
        self._update_emphasis()
        super().focusOutEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        palette = self.palette()
        accent = palette.color(QPalette.ColorRole.Link)
        muted = palette.color(QPalette.ColorRole.PlaceholderText)
        if not self.isEnabled():
            accent = muted
        track = QColor(muted)
        track.setAlpha(55)
        y = self.height() / 2
        x = self._thumb_x()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(track)
        painter.drawRoundedRect(QRectF(12, y - 6, max(0, self.width() - 24), 12), 6, 6)
        start = x + 6 if self._upside_down() else 12
        end = self.width() - 12 if self._upside_down() else x - 6
        painter.setBrush(accent)
        painter.drawRoundedRect(QRectF(start, y - 6, max(0, end - start), 12), 6, 6)
        # A gap separates the active and inactive tracks from the vertical handle.
        painter.setBrush(palette.color(QPalette.ColorRole.Window))
        painter.drawRoundedRect(QRectF(x - 5, y - 7, 10, 14), 3, 3)
        if self._emphasis > 0 and self.isEnabled():
            halo = QColor(accent)
            halo.setAlpha(round(30 * self._emphasis))
            painter.setBrush(halo)
            painter.drawRoundedRect(QRectF(x - 9, y - 14, 18, 28), 9, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent)
        handle_width = 4 - self._emphasis
        painter.drawRoundedRect(QRectF(x - handle_width / 2, y - 12, handle_width, 24), 2, 2)
        stop = 16 if self._upside_down() else self.width() - 16
        painter.drawEllipse(QPointF(stop, y), 1.5, 1.5)
