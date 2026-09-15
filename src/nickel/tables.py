from __future__ import annotations

from PySide6.QtGui import QColor, QTextDocument, QTextFrameFormat, QTextTable, QTextTableFormat


def style_tables(document: QTextDocument, *, for_print: bool = False) -> None:
    """Use a stronger header fill and subtle row shading for Markdown tables."""
    frames = list(document.rootFrame().childFrames())
    while frames:
        frame = frames.pop()
        frames.extend(frame.childFrames())
        if not isinstance(frame, QTextTable):
            continue
        table_format = QTextTableFormat(frame.format())
        table_format.setBorder(0)
        table_format.setBorderStyle(QTextFrameFormat.BorderStyle.BorderStyle_None)
        table_format.setBorderCollapse(True)
        table_format.setCellPadding(5 if for_print else 6)
        table_format.setCellSpacing(0)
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
