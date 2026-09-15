from __future__ import annotations

from PySide6.QtGui import QTextCursor, QTextDocument, QTextFormat

HEADING_SCALES = (2.0, 1.67, 1.42, 1.25, 1.12, 1.04)

BODY_FONT_FAMILY = "Outfit"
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
    "Outfit-Regular.ttf",
    "Outfit-SemiBold.ttf",
    "Outfit-Bold.ttf",
    "Vazirmatn-Regular.ttf",
)


def wrap_code_blocks(document: QTextDocument) -> None:
    """Allow visual code wrapping without changing the Markdown's line breaks."""
    # Qt imports fenced code as non-wrapping paragraphs, allowing a long line
    # to shift the entire document horizontally, including ordinary prose.
    block = document.begin()
    while block.isValid():
        block_format = block.blockFormat()
        if (
            block_format.hasProperty(QTextFormat.Property.BlockCodeFence)
            and block_format.nonBreakableLines()
        ):
            block_format.setNonBreakableLines(False)
            QTextCursor(block).setBlockFormat(block_format)
        block = block.next()
