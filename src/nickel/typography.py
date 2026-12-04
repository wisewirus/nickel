from __future__ import annotations

from PySide6.QtGui import QTextBlockFormat, QTextCursor, QTextDocument, QTextFormat

HEADING_SCALES = (2.0, 1.67, 1.42, 1.25, 1.12, 1.04)

BODY_FONT_FAMILY = "Google Sans 18pt"
ARABIC_FONT_FAMILY = "Vazirmatn"
BODY_FONT_FAMILIES = (
    BODY_FONT_FAMILY,
    ARABIC_FONT_FAMILY,
    "Noto Sans",
    "Segoe UI",
    "Arial",
    "Sans Serif",
)
CODE_FONT_FAMILY = "Cascadia Mono"
# Match the PDF's 10 pt code alongside 11 pt body text at every editor zoom.
CODE_FONT_SCALE = 10 / 11
CODE_FONT_FAMILIES = (
    CODE_FONT_FAMILY,
    "Cascadia Code",
    "Noto Sans Mono",
    "monospace",
)

BUNDLED_FONT_FILES = (
    "CascadiaMono-Regular.ttf",
    "GoogleSans-Regular.ttf",
    "GoogleSans-SemiBold.ttf",
    "GoogleSans-Bold.ttf",
    "Vazirmatn-Regular.ttf",
)


def set_code_block_padding(block_format: QTextBlockFormat, enabled: bool) -> None:
    # Block margins inset every visual line, including continuations after wrapping.
    block_format.setNonBreakableLines(False)
    block_format.setLeftMargin(16 if enabled else 0)
    block_format.setRightMargin(16 if enabled else 0)
    block_format.setLineHeight(
        115 if enabled else 100,
        QTextBlockFormat.LineHeightTypes.ProportionalHeight.value,
    )


def style_code_blocks(document: QTextDocument) -> None:
    """Pad code and let it wrap without changing the Markdown's line breaks."""
    block = document.begin()
    while block.isValid():
        block_format = block.blockFormat()
        if block_format.hasProperty(QTextFormat.Property.BlockCodeFence):
            set_code_block_padding(block_format, True)
            if block_format != block.blockFormat():
                QTextCursor(block).setBlockFormat(block_format)
        block = block.next()
