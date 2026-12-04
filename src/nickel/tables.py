from __future__ import annotations

from collections.abc import Iterator

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
    QTextFrameFormat,
    QTextTable,
    QTextTableFormat,
)

TABLE_ALIGNMENTS = {
    "left": Qt.AlignmentFlag.AlignLeft,
    "center": Qt.AlignmentFlag.AlignHCenter,
    "right": Qt.AlignmentFlag.AlignRight,
}


def _tables(document: QTextDocument) -> Iterator[QTextTable]:
    frames = list(reversed(document.rootFrame().childFrames()))
    while frames:
        frame = frames.pop()
        if isinstance(frame, QTextTable):
            yield frame
        frames.extend(reversed(frame.childFrames()))


def append_table_layout(markdown: str, document: QTextDocument) -> str:
    # GFM has column alignment syntax. Whole-table positioning is Nickel metadata.
    directions = {TABLE_ALIGNMENTS[key]: key for key in ("center", "right")}
    entries = []
    for index, table in enumerate(_tables(document)):
        direction = directions.get(table.format().alignment())
        if direction is not None:
            entries.append(f"{index}:{direction}")
    if entries:
        return markdown.rstrip("\n") + f"\n\n<!-- wtype:tables:v1 {','.join(entries)} -->\n\n"
    return markdown


def restore_table_layout(document: QTextDocument, entries: dict[str, Qt.AlignmentFlag]) -> None:
    if not entries:
        return
    for index, table in enumerate(_tables(document)):
        alignment = entries.get(str(index))
        if alignment is not None:
            table_format = table.format()
            table_format.setAlignment(alignment)
            table.setFormat(table_format)


def fix_imported_table_headers(document: QTextDocument) -> None:
    for table in _tables(document):
        cursor = table.firstCursorPosition()
        first = cursor.block()
        previous = first.previous()
        if not previous.isValid() or first.text():
            continue
        previous_format = previous.blockFormat()
        if (
            (previous_format.hasProperty(QTextFormat.Property.BlockCodeFence)
             or previous_format.intProperty(QTextFormat.Property.BlockQuoteLevel))
            and cursor.position() < table.cellAt(0, 0).lastCursorPosition().position()
        ):
            # Qt inserts an empty paragraph before the first header after a fence or quote.
            cursor.deleteChar()
            block_format = cursor.blockFormat()
            block_format.setTopMargin(0)
            block_format.setBottomMargin(0)
            cursor.setBlockFormat(block_format)
            cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock,
                                QTextCursor.MoveMode.KeepAnchor)
            heading = QTextCharFormat()
            heading.setFontWeight(QFont.Weight.Bold)
            cursor.mergeCharFormat(heading)


def separate_tables_from_code(document: QTextDocument) -> None:
    # Qt closes a fence when it encounters a prose block. Without one here,
    # it writes the closing backticks halfway through the first table row.
    for table in _tables(document):
        cursor = table.firstCursorPosition()
        previous = cursor.block().previous()
        if previous.isValid() and previous.blockFormat().hasProperty(
            QTextFormat.Property.BlockCodeFence
        ):
            cursor.setPosition(table.firstPosition() - 1)
            cursor.insertBlock(QTextBlockFormat(), QTextCharFormat())


def style_tables(document: QTextDocument, *, for_print: bool = False) -> None:
    """Use a stronger header fill and subtle row shading for Markdown tables."""
    for frame in _tables(document):
        table_format = QTextTableFormat(frame.format())
        table_format.setBorder(0)
        table_format.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_None)
        table_format.setBorderCollapse(True)
        table_format.setCellPadding(5 if for_print else 6)
        table_format.setCellSpacing(0)
        table_format.setTopMargin(8)
        table_format.setBottomMargin(8)
        table_format.setHeaderRowCount(1)
        if table_format != frame.format():
            frame.setFormat(table_format)
        for row in range(frame.rows()):
            # Transparent neutral fills suit both light and dark editor themes
            # and retain a darker header on the white PDF page.
            background = QColor(128, 128, 128, 64 if row == 0 else (18 if row % 2 else 32))
            for column in range(frame.columns()):
                cell = frame.cellAt(row, column)
                if cell.row() != row or cell.column() != column:
                    continue
                cell_format = cell.format().toTableCellFormat()
                cell_format.setBorder(0)
                cell_format.setBackground(background)
                if cell_format != cell.format():
                    cell.setFormat(cell_format)
