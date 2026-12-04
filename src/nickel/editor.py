from __future__ import annotations

import re

from PySide6.QtCore import QMimeData, QPoint, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QSyntaxHighlighter,
    QTextBlock,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextDocumentFragment,
    QTextFormat,
    QTextListFormat,
    QWheelEvent,
)
from PySide6.QtWidgets import QInputDialog, QTextEdit, QWidget

from nickel import alternatives, text_layout
from nickel.tables import TABLE_ALIGNMENTS, fix_imported_table_headers, style_tables
from nickel.typography import (
    BODY_FONT_FAMILIES,
    CODE_FONT_FAMILIES,
    CODE_FONT_SCALE,
    HEADING_SCALES,
    set_code_block_padding,
    style_code_blocks,
)


class MarkdownHighlighter(QSyntaxHighlighter):
    """Adds view-only heading and code typography without changing Markdown."""

    _SCALE = HEADING_SCALES

    def __init__(self, document: QTextDocument, base_size: float) -> None:
        super().__init__(document)
        self._base_size = base_size
        self._color: QColor | None = None
        self._code_background = QColor(128, 128, 128, 28)

    def point_size(self, level: int) -> float:
        if not 1 <= level <= len(self._SCALE):
            return self._base_size
        return self._base_size * self._SCALE[level - 1]

    def set_base_size(self, base_size: float) -> None:
        self._base_size = base_size
        self.rehighlight()

    def set_color(self, color: str) -> None:
        self._color = QColor(color)
        self.rehighlight()

    def set_code_background(self, color: QColor) -> None:
        self._code_background = QColor(color)
        self.rehighlight()

    def _code_font_format(self) -> QTextCharFormat:
        char_format = QTextCharFormat()
        char_format.setFontFixedPitch(True)
        char_format.setFontFamilies(list(CODE_FONT_FAMILIES))
        # Imported Markdown carries an explicit code size. Override it in the
        # view so writing-size and zoom changes apply without editing content.
        char_format.setFontPointSize(self._base_size * CODE_FONT_SCALE)
        return char_format

    def highlightBlock(self, text: str) -> None:  # noqa: N802 (Qt override)
        block = self.currentBlock()
        block_format = block.blockFormat()
        if block_format.hasProperty(QTextFormat.Property.BlockCodeFence):
            self.setFormat(0, block.length() - 1, self._code_font_format())
            return

        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            if fragment.isValid() and fragment.charFormat().fontFixedPitch():
                code_format = self._code_font_format()
                code_format.setBackground(self._code_background)
                self.setFormat(
                    fragment.position() - block.position(),
                    fragment.length(),
                    code_format,
                )
            iterator += 1

        level = block_format.headingLevel()
        if 1 <= level <= len(self._SCALE):
            heading_format = QTextCharFormat()
            heading_format.setFontPointSize(self.point_size(level))
            heading_format.setFontWeight(
                QFont.Weight.Bold if level <= 2 else QFont.Weight.DemiBold
            )
            if self._color is not None:
                heading_format.setForeground(self._color)
            self.setFormat(0, block.length() - 1, heading_format)


class MarkdownEditor(QTextEdit):
    """A QTextEdit that exposes semantic Markdown formatting commands."""

    markdown_changed = Signal(str)
    format_state_changed = Signal()
    table_state_changed = Signal(bool)
    zoom_requested = Signal(int)

    _INLINE_RULES = (
        (re.compile(r"\*\*([^*\n]+)\*\*$"), "bold"),
        (re.compile(r"~~([^~\n]+)~~$"), "strike"),
        (re.compile(r"`([^`\n]+)`$"), "code"),
        (re.compile(r"(?<!\*)\*([^*\n]+)\*$"), "italic"),
    )
    _PASTED_BLOCK_MARKUP = re.compile(
        r"(?m)^[ \t]{0,3}(?:"
        r"#{1,6}[ \t]+|"
        r">[ \t]?|"
        r"(?:[-+*]|\d+[.)])[ \t]+|"
        r"`{3,}|~{3,}|"
        r"(?:-{3,}|_{3,}|\*{3,})[ \t]*$"
        r")"
    )
    _PASTED_TABLE_DIVIDER = re.compile(
        r"(?m)^[ \t]*\|?[ \t]*:?-{3,}:?[ \t]*"
        r"(?:\|[ \t]*:?-{3,}:?[ \t]*)+\|?[ \t]*$"
    )
    _PASTED_INLINE_MARKUP = re.compile(
        r"(?:\*\*[^*\n]+\*\*|~~[^~\n]+~~|`[^`\n]+`|"
        r"!?\[[^\]\n]+\]\([^\s)]+(?:[ \t]+[\"'][^\n]*[\"'])?\))"
    )

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._loading = False
        self._input_rule_just_applied = False
        self._zoom_wheel_delta = 0
        self.setAcceptRichText(False)
        self.setTabChangesFocus(False)
        self.setUndoRedoEnabled(True)
        self.setPlaceholderText("Start writing…")
        self.setFrameShape(QTextEdit.Shape.NoFrame)

        editor_font = self._body_font(self.font())
        self.setFont(editor_font)
        self.document().setDefaultFont(editor_font)
        self.document().setDefaultCursorMoveStyle(Qt.CursorMoveStyle.VisualMoveStyle)
        option = self.document().defaultTextOption()
        option.setTextDirection(Qt.LayoutDirection.LayoutDirectionAuto)
        self.document().setDefaultTextOption(option)
        self._code_background = QColor(128, 128, 128, 28)
        self._code_ranges: list[tuple[QTextBlock, QTextBlock]] = []
        self._search_matches: list[QTextCursor] = []
        self._markdown_highlighter = MarkdownHighlighter(
            self.document(),
            max(self.font().pointSizeF(), 1.0),
        )

        self.textChanged.connect(self._on_text_changed)
        self.cursorPositionChanged.connect(self._on_cursor_changed)
        self.selectionChanged.connect(self.format_state_changed)

    def configure_typography(self, font: QFont) -> None:
        # Keep a document position on screen through reflow. A pixel scroll
        # offset points at entirely different text after changing the font size.
        scrollbar = self.verticalScrollBar()
        at_top = scrollbar.value() == scrollbar.minimum()
        anchor = self.cursorForPosition(QPoint(0, self.fontMetrics().height() // 2))
        caret = self.textCursor()
        preserve_caret = (
            self.hasFocus() and self.viewport().rect().intersects(self.cursorRect(caret))
        )
        if preserve_caret:
            anchor = caret
        anchor_y = self.cursorRect(anchor).top()

        editor_font = self._body_font(font)
        stylesheet = f"QTextEdit {{ font-size: {editor_font.pointSizeF():g}pt; }}"
        if self.styleSheet() != stylesheet:
            self.setStyleSheet(stylesheet)
        self.setFont(editor_font)
        self.document().setDefaultFont(editor_font)
        self._markdown_highlighter.set_base_size(
            max(editor_font.pointSizeF(), 1.0)
        )
        # Rehighlighting after a font change can clear unformatted blocks'
        # line layouts without invalidating Qt's cached block geometry. Mark
        # the whole layout dirty so plain paragraphs and list items reflow too.
        self.document().markContentsDirty(0, self.document().characterCount())
        # Resolve the layout before restoring the anchor, including blocks
        # outside the viewport that Qt would otherwise lay out lazily.
        self.document().documentLayout().documentSize()
        if at_top and not preserve_caret:
            scrollbar.setValue(scrollbar.minimum())
        else:
            scrollbar.setValue(scrollbar.value() + self.cursorRect(anchor).top() - anchor_y)
        self.viewport().update()

    def wheelEvent(self, event: QWheelEvent) -> None:  # noqa: N802 (Qt override)
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self._zoom_wheel_delta += event.angleDelta().y()
            steps = int(self._zoom_wheel_delta / 120)
            if steps:
                self._zoom_wheel_delta -= steps * 120
                self.zoom_requested.emit(steps)
            event.accept()
            return
        self._zoom_wheel_delta = 0
        super().wheelEvent(event)

    @staticmethod
    def _body_font(font: QFont) -> QFont:
        body_font = QFont(font)
        body_font.setFamilies(list(BODY_FONT_FAMILIES))
        body_font.setFixedPitch(False)
        return body_font

    def set_heading_color(self, color: str) -> None:
        self._markdown_highlighter.set_color(color)

    def set_code_background(self, color: QColor) -> None:
        self._code_background = QColor(color)
        self._markdown_highlighter.set_code_background(color)
        self._refresh_code_block_backgrounds()

    def heading_point_size(self, level: int) -> float:
        return self._markdown_highlighter.point_size(level)

    def set_markdown(self, markdown: str) -> None:
        self._loading = True
        try:
            self._code_ranges.clear()
            self._search_matches.clear()
            self.setExtraSelections([])
            alternatives.load(self.document(), markdown)
            style_code_blocks(self.document())
            style_tables(self.document())
            self.document().clearUndoRedoStacks()
            self.document().setModified(False)
            cursor = self.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            self.setTextCursor(cursor)
        finally:
            self._loading = False
        self._markdown_highlighter.rehighlight()
        self._refresh_code_block_backgrounds()
        self._on_cursor_changed()

    def markdown(self) -> str:
        return alternatives.serialize(self.document())

    def active_markdown(self) -> str:
        return text_layout.to_markdown(self.document())

    def insertFromMimeData(self, source: QMimeData) -> None:  # noqa: N802 (Qt override)
        """Render recognizable plain-text Markdown pasted into an empty block.

        QTextEdit otherwise treats clipboard Markdown as literal text. Restricting
        conversion to an empty insertion block avoids reinterpreting ordinary text
        pasted into the middle of an existing paragraph.
        """

        if source.hasText() and self._is_code_block():
            self.textCursor().insertText(source.text())
            return
        if source.hasText() and self._looks_like_markdown(source.text()):
            cursor = self.textCursor()
            cursor.beginEditBlock()
            frame = alternatives.current_frame(cursor)
            if (
                frame is not None
                and cursor.selectionStart() == frame.firstPosition()
                and cursor.selectionEnd() == frame.lastPosition()
            ):
                alternatives.replace_contents(frame, source.text())
                cursor.endEditBlock()
                self.setTextCursor(frame.lastCursorPosition())
                return
            if cursor.hasSelection():
                cursor.removeSelectedText()
            if not cursor.block().text():
                parsed = QTextDocument()
                parsed.setDefaultFont(self.document().defaultFont())
                # Normalize the table frames before the fragment enters the undo group.
                parsed.setMarkdown(source.text(), text_layout.DIALECT)
                fix_imported_table_headers(parsed)
                style_code_blocks(parsed)
                style_tables(parsed)
                text_layout.style_lists(parsed)
                cursor.insertFragment(QTextDocumentFragment(parsed))
            else:
                cursor.insertText(source.text())
            cursor.endEditBlock()
            self.setTextCursor(cursor)
            return
        super().insertFromMimeData(source)

    @classmethod
    def _looks_like_markdown(cls, text: str) -> bool:
        return bool(
            cls._PASTED_BLOCK_MARKUP.search(text)
            or cls._PASTED_TABLE_DIVIDER.search(text)
            or cls._PASTED_INLINE_MARKUP.search(text)
        )

    def _on_text_changed(self) -> None:
        if not self._loading:
            self._refresh_code_block_backgrounds()
            self.markdown_changed.emit(self.markdown())

    def _refresh_code_block_backgrounds(self) -> None:
        selections: list[QTextEdit.ExtraSelection] = []
        document = self.document()
        ranges: list[tuple[QTextBlock, QTextBlock]] = []
        block = document.begin()
        while block.isValid():
            if block.blockFormat().hasProperty(QTextFormat.Property.BlockCodeFence):
                if (
                    ranges and ranges[-1][1] == block.previous()
                    and document.characterAt(block.position() - 1) == "\u2029"
                ):
                    ranges[-1] = ranges[-1][0], block
                else:
                    ranges.append((block, block))
            block = block.next()
        if self._code_ranges or ranges:
            self._code_ranges = ranges
            self.viewport().update()
        for frame in document.rootFrame().childFrames():
            if frame.frameFormat().hasProperty(alternatives.PROPERTY):
                selection = QTextEdit.ExtraSelection()
                selection.cursor = alternatives.contents(frame)
                selection.format.setBackground(QColor(128, 128, 128, 18))
                selections.append(selection)
        for match in self._search_matches:
            selection = QTextEdit.ExtraSelection()
            selection.cursor = match
            selection.format.setBackground(self.palette().color(QPalette.ColorRole.Highlight))
            selection.format.setForeground(self.palette().color(QPalette.ColorRole.HighlightedText))
            selections.append(selection)
        self.setExtraSelections(selections)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802 (Qt override)
        if self._code_ranges:
            painter = QPainter(self.viewport())
            painter.setClipRect(event.rect())
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(self._code_background)
            area = QRectF(event.rect())
            layout = self.document().documentLayout()
            x = -self.horizontalScrollBar().value()
            y = -self.verticalScrollBar().value()
            for first, last in self._code_ranges:
                rect = layout.blockBoundingRect(first)
                if rect.top() + y - 2 > area.bottom():
                    continue
                rect.setBottom(layout.blockBoundingRect(last).bottom())
                block_format = first.blockFormat()
                rect.adjust(0, -2, block_format.leftMargin() + block_format.rightMargin(), 2)
                rect.translate(x, y)
                if rect.intersects(area):
                    painter.drawRoundedRect(rect, 9, 9)
            painter.end()
        super().paintEvent(event)

    def set_search_matches(self, matches: list[QTextCursor]) -> None:
        """Highlight search results without changing document formatting or undo."""
        self._search_matches = [QTextCursor(match) for match in matches]
        self._refresh_code_block_backgrounds()

    def _on_cursor_changed(self) -> None:
        if self._loading:
            return
        self.format_state_changed.emit()
        self.table_state_changed.emit(self.textCursor().currentTable() is not None)

    # Inline formatting -------------------------------------------------
    def toggle_bold(self) -> None:
        current = self.textCursor().charFormat().fontWeight()
        char_format = QTextCharFormat()
        char_format.setFontWeight(
            QFont.Weight.Normal if current >= QFont.Weight.Bold else QFont.Weight.Bold
        )
        self._merge_character_format(char_format)

    def toggle_italic(self) -> None:
        char_format = QTextCharFormat()
        char_format.setFontItalic(not self.textCursor().charFormat().fontItalic())
        self._merge_character_format(char_format)

    def toggle_strikethrough(self) -> None:
        char_format = QTextCharFormat()
        current = self.textCursor().charFormat().fontStrikeOut()
        char_format.setFontStrikeOut(not current)
        self._merge_character_format(char_format)

    def toggle_inline_code(self) -> None:
        current = self.textCursor().charFormat().fontFixedPitch()
        char_format = QTextCharFormat()
        char_format.setFontFixedPitch(not current)
        if not current:
            char_format.setFontFamilies(list(CODE_FONT_FAMILIES))
        else:
            char_format.clearProperty(QTextFormat.Property.FontFamilies)
        self._merge_character_format(char_format)

    def insert_or_edit_link(self) -> None:
        cursor = self.textCursor()
        existing = cursor.charFormat().anchorHref()
        url, accepted = QInputDialog.getText(
            self,
            "Insert link",
            "URL:",
            text=existing or "https://",
        )
        if not accepted or not url.strip():
            return
        url = url.strip()
        cursor.beginEditBlock()
        if not cursor.hasSelection():
            cursor.insertText(url)
            cursor.movePosition(
                QTextCursor.MoveOperation.PreviousCharacter,
                QTextCursor.MoveMode.KeepAnchor,
                len(url),
            )
        char_format = QTextCharFormat()
        char_format.setAnchor(True)
        char_format.setAnchorHref(url)
        char_format.setFontUnderline(True)
        cursor.mergeCharFormat(char_format)
        cursor.clearSelection()
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    def _merge_character_format(self, char_format: QTextCharFormat) -> None:
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.mergeCharFormat(char_format)
        cursor.endEditBlock()
        self.mergeCurrentCharFormat(char_format)
        self.format_state_changed.emit()

    # Block formatting --------------------------------------------------
    def set_text_alignment(self, alignment: Qt.AlignmentFlag) -> None:
        fmt = QTextBlockFormat()
        # Qt's default left alignment means "start" in RTL paragraphs.
        # Word-style alignment buttons always refer to the physical page edge.
        if alignment in (Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight):
            alignment |= Qt.AlignmentFlag.AlignAbsolute
        fmt.setAlignment(alignment)
        cursor = self.textCursor()
        cursor.mergeBlockFormat(fmt)
        self.setTextCursor(cursor)
        self.format_state_changed.emit()

    def set_text_direction(self, direction: Qt.LayoutDirection) -> None:
        cursor = self.textCursor()
        if not cursor.hasSelection():
            fmt = QTextBlockFormat()
            fmt.setLayoutDirection(direction)
            cursor.mergeBlockFormat(fmt)
        else:
            # Qt does not use character-format direction for bidi layout.
            # Unicode isolates keep selected phrases together and persist in
            # plain Markdown, without reversing the letters within words.
            start, end = cursor.selectionStart(), cursor.selectionEnd()
            backwards = cursor.position() == start
            ranges = []
            block = self.document().findBlock(start)
            while block.isValid() and block.position() < end:
                left = max(start, block.position())
                right = min(end, block.position() + block.length() - 1)
                if left < right:
                    ranges.append((left, right))
                block = block.next()
            tracked = QTextCursor(cursor)
            cursor.beginEditBlock()
            for left, right in reversed(ranges):
                edit = QTextCursor(self.document())
                # Reusing the same selection changes the existing isolate,
                # instead of accumulating invisible wrappers on every click.
                outer_left, outer_right = left, right
                if self.document().characterAt(left - 1) in ("\u2066", "\u2067", "\u2068"):
                    outer_left -= 1
                if self.document().characterAt(right) == "\u2069":
                    outer_right += 1
                depth = 0
                paired = False
                for position in range(outer_left, outer_right):
                    char = self.document().characterAt(position)
                    if char in ("\u2066", "\u2067", "\u2068"):
                        depth += 1
                    elif char == "\u2069":
                        depth -= 1
                    if depth <= 0:
                        paired = position == outer_right - 1 and char == "\u2069"
                        break
                if paired:
                    edit.setPosition(outer_right - 1)
                    edit.deleteChar()
                    edit.setPosition(outer_left)
                    edit.deleteChar()
                    left, right = outer_left, outer_right - 2
                if direction != Qt.LayoutDirection.LayoutDirectionAuto:
                    edit.setPosition(right)
                    edit.insertText("\u2069")
                    edit.setPosition(left)
                    edit.insertText("\u2067" if direction == Qt.LayoutDirection.RightToLeft
                                    else "\u2066")
            cursor.endEditBlock()
            # Keep only the visible selection selected for another direction
            # click; QTextCursor tracks UTF-16 positions through the edits.
            start, end = tracked.selectionStart(), tracked.selectionEnd()
            if self.document().characterAt(end - 1) == "\u2069":
                end -= 1
            cursor.setPosition(end if backwards else start)
            cursor.setPosition(start if backwards else end, QTextCursor.MoveMode.KeepAnchor)
        self.setTextCursor(cursor)
        self.format_state_changed.emit()

    def _text_direction(self) -> Qt.LayoutDirection:
        cursor = self.textCursor()
        stack: list[str] = []
        for position in range(cursor.block().position(), cursor.position()):
            char = self.document().characterAt(position)
            if char in ("\u2066", "\u2067", "\u2068"):
                stack.append(char)
            elif char == "\u2069" and stack:
                stack.pop()
        if stack:
            return {"\u2066": Qt.LayoutDirection.LeftToRight,
                    "\u2067": Qt.LayoutDirection.RightToLeft,
                    "\u2068": Qt.LayoutDirection.LayoutDirectionAuto}[stack[-1]]
        return cursor.blockFormat().layoutDirection()

    def set_heading(self, level: int) -> None:
        cursor = self.textCursor()
        current_level = cursor.blockFormat().headingLevel()
        target = 0 if level == current_level else level
        block_format = cursor.blockFormat()
        block_format.setHeadingLevel(target)
        cursor.beginEditBlock()
        cursor.setBlockFormat(block_format)
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        self._markdown_highlighter.rehighlight()
        self._refresh_code_block_backgrounds()
        self.format_state_changed.emit()

    def set_paragraph(self) -> None:
        cursor = self.textCursor()
        block_format = cursor.blockFormat()
        block_format.setHeadingLevel(0)
        if block_format.hasProperty(QTextFormat.Property.BlockCodeFence):
            set_code_block_padding(block_format, False)
        block_format.clearProperty(QTextFormat.Property.BlockCodeFence)
        block_format.clearProperty(QTextFormat.Property.BlockCodeLanguage)
        block_format.clearProperty(QTextFormat.Property.BlockQuoteLevel)
        cursor.setBlockFormat(block_format)
        self._markdown_highlighter.rehighlightBlock(cursor.block())
        self._refresh_code_block_backgrounds()
        self.format_state_changed.emit()

    def toggle_bullet_list(self) -> None:
        self._toggle_list(QTextListFormat.Style.ListDisc)

    def toggle_numbered_list(self) -> None:
        self._toggle_list(QTextListFormat.Style.ListDecimal)

    def _toggle_list(self, style: QTextListFormat.Style) -> None:
        cursor = self.textCursor()
        current_list = cursor.currentList()
        cursor.beginEditBlock()
        if current_list is not None and current_list.format().style() == style:
            block = cursor.block()
            current_list.remove(block)
            block_format = cursor.blockFormat()
            block_format.setIndent(0)
            block_format.setObjectIndex(-1)
            cursor.setBlockFormat(block_format)
        else:
            list_format = QTextListFormat()
            list_format.setStyle(style)
            list_format.setIndent(1)
            cursor.createList(list_format)
            text_layout.style_lists(self.document())
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        self.format_state_changed.emit()

    def toggle_blockquote(self) -> None:
        cursor = self.textCursor()
        block_format = cursor.blockFormat()
        current = block_format.intProperty(QTextFormat.Property.BlockQuoteLevel)
        if current:
            block_format.clearProperty(QTextFormat.Property.BlockQuoteLevel)
        else:
            block_format.setProperty(QTextFormat.Property.BlockQuoteLevel, 1)
        cursor.setBlockFormat(block_format)
        self.format_state_changed.emit()

    def toggle_code_block(self) -> None:
        cursor = self.textCursor()
        block_format = cursor.blockFormat()
        enabled = block_format.hasProperty(QTextFormat.Property.BlockCodeFence)
        if enabled:
            block_format.clearProperty(QTextFormat.Property.BlockCodeFence)
            block_format.clearProperty(QTextFormat.Property.BlockCodeLanguage)
        else:
            block_format.setProperty(QTextFormat.Property.BlockCodeFence, "`")
            block_format.setProperty(QTextFormat.Property.BlockCodeLanguage, "")
        set_code_block_padding(block_format, not enabled)
        cursor.setBlockFormat(block_format)
        self._markdown_highlighter.rehighlightBlock(cursor.block())
        self._refresh_code_block_backgrounds()
        self.format_state_changed.emit()

    def insert_horizontal_rule(self) -> None:
        cursor = self.textCursor()
        cursor.beginEditBlock()
        if cursor.block().text():
            cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock)
            rule_format = QTextBlockFormat()
            rule_format.setProperty(
                QTextFormat.Property.BlockTrailingHorizontalRulerWidth,
                1,
            )
            cursor.insertBlock(rule_format)
        else:
            rule_format = cursor.blockFormat()
            rule_format.setProperty(
                QTextFormat.Property.BlockTrailingHorizontalRulerWidth,
                1,
            )
            cursor.setBlockFormat(rule_format)
        cursor.insertBlock()
        cursor.endEditBlock()
        self.setTextCursor(cursor)

    # Tables ------------------------------------------------------------
    def set_table_alignment(self, alignment: Qt.AlignmentFlag) -> None:
        table = self.textCursor().currentTable()
        if table is None:
            return
        table_format = table.format()
        if table_format.alignment() != alignment:
            table_format.setAlignment(alignment)
            table.setFormat(table_format)
        self.format_state_changed.emit()

    def insert_table(self) -> None:
        cursor = self.textCursor()
        if cursor.currentTable() is not None:
            return
        cursor.beginEditBlock()
        table = cursor.insertTable(3, 3)
        for column in range(3):
            header_cursor = table.cellAt(0, column).firstCursorPosition()
            header_cursor.insertText(f"Column {column + 1}")
        first_header = table.cellAt(0, 0).firstCursorPosition()
        first_header.movePosition(
            QTextCursor.MoveOperation.EndOfBlock,
            QTextCursor.MoveMode.KeepAnchor,
        )
        style_tables(self.document())
        cursor.endEditBlock()
        self.setTextCursor(first_header)

    def add_table_row(self) -> None:
        cursor = self.textCursor()
        table = cursor.currentTable()
        if table is None:
            return
        cell = table.cellAt(cursor)
        cursor.beginEditBlock()
        table.insertRows(cell.row() + 1, 1)
        style_tables(self.document())
        cursor.endEditBlock()

    def add_table_column(self) -> None:
        cursor = self.textCursor()
        table = cursor.currentTable()
        if table is None:
            return
        cell = table.cellAt(cursor)
        cursor.beginEditBlock()
        table.insertColumns(cell.column() + 1, 1)
        style_tables(self.document())
        cursor.endEditBlock()

    def delete_table_row(self) -> None:
        cursor = self.textCursor()
        table = cursor.currentTable()
        if table is None or table.rows() <= 2:
            return
        cursor.beginEditBlock()
        table.removeRows(table.cellAt(cursor).row(), 1)
        style_tables(self.document())
        cursor.endEditBlock()

    def delete_table_column(self) -> None:
        cursor = self.textCursor()
        table = cursor.currentTable()
        if table is None or table.columns() <= 1:
            return
        cursor.beginEditBlock()
        table.removeColumns(table.cellAt(cursor).column(), 1)
        style_tables(self.document())
        cursor.endEditBlock()

    # State -------------------------------------------------------------
    def format_state(self) -> dict[str, bool]:
        cursor = self.textCursor()
        char_format = cursor.charFormat()
        block_format = cursor.blockFormat()
        current_list = cursor.currentList()
        alignment = block_format.alignment()
        if (
            not alignment & Qt.AlignmentFlag.AlignAbsolute
            and cursor.block().textDirection() == Qt.LayoutDirection.RightToLeft
        ):
            if alignment == Qt.AlignmentFlag.AlignLeft:
                alignment = Qt.AlignmentFlag.AlignRight
            elif alignment == Qt.AlignmentFlag.AlignRight:
                alignment = Qt.AlignmentFlag.AlignLeft
        direction = self._text_direction()
        state = {
            "format.align_left": bool(alignment & Qt.AlignmentFlag.AlignLeft),
            "format.align_center": bool(alignment & Qt.AlignmentFlag.AlignHCenter),
            "format.align_right": bool(alignment & Qt.AlignmentFlag.AlignRight),
            "format.direction_ltr": direction == Qt.LayoutDirection.LeftToRight,
            "format.direction_rtl": direction == Qt.LayoutDirection.RightToLeft,
            "format.direction_auto": direction == Qt.LayoutDirection.LayoutDirectionAuto,
            "format.bold": char_format.fontWeight() >= QFont.Weight.Bold,
            "format.italic": char_format.fontItalic(),
            "format.strike": char_format.fontStrikeOut(),
            "format.inline_code": char_format.fontFixedPitch(),
            "format.paragraph": block_format.headingLevel() == 0,
            "format.bullet_list": bool(
                current_list
                and current_list.format().style() == QTextListFormat.Style.ListDisc
            ),
            "format.numbered_list": bool(
                current_list
                and current_list.format().style() == QTextListFormat.Style.ListDecimal
            ),
            "format.blockquote": bool(
                block_format.intProperty(QTextFormat.Property.BlockQuoteLevel)
            ),
            "format.code_block": block_format.hasProperty(
                QTextFormat.Property.BlockCodeFence
            ),
        }
        for level in range(1, 7):
            state[f"format.h{level}"] = block_format.headingLevel() == level
        table = cursor.currentTable()
        table_alignment = None
        if table is not None:
            table_alignment = table.format().alignment() or Qt.AlignmentFlag.AlignLeft
        for key, alignment in TABLE_ALIGNMENTS.items():
            state[f"table.align_{key}"] = table_alignment == alignment
        return state

    # Keyboard input rules ---------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802 (Qt override)
        if (
            event.key() == Qt.Key.Key_Backspace
            and self._input_rule_just_applied
            and self.document().isUndoAvailable()
        ):
            self.document().undo()
            self._input_rule_just_applied = False
            return

        self._input_rule_just_applied = False

        if event.key() in (
            Qt.Key.Key_Tab,
            Qt.Key.Key_Backtab,
        ) and self._move_in_table(backwards=event.key() == Qt.Key.Key_Backtab):
            return

        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            cursor = self.textCursor()
            marker = cursor.block().text().strip()
            fence = cursor.blockFormat().stringProperty(QTextFormat.Property.BlockCodeFence)
            if (
                not cursor.hasSelection()
                and re.fullmatch(r"`{3,}|~{3,}", marker)
                and (not fence or marker[0] == fence[0])
            ):
                self._convert_code_fence(cursor, marker[0], closing=bool(fence))
                return
            if not cursor.hasSelection() and not fence and marker == "---":
                self._convert_marker_to_horizontal_rule()
                return

        super().keyPressEvent(event)

        if event.text() == " ":
            self._apply_block_input_rule()
        elif event.text() in {"*", "~", "`"}:
            self._apply_inline_input_rule()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802 (Qt override)
        self._input_rule_just_applied = False
        super().mousePressEvent(event)

    def _is_code_block(self) -> bool:
        return self.textCursor().blockFormat().hasProperty(
            QTextFormat.Property.BlockCodeFence
        )

    def _apply_block_input_rule(self) -> None:
        if self._is_code_block():
            return
        text = self.textCursor().block().text()
        heading = re.fullmatch(r"(#{1,6}) ", text)
        action: str | None = None
        level = 0
        if heading:
            action = "heading"
            level = len(heading.group(1))
        elif text in {"- ", "* "}:
            action = "bullet"
        elif text == "1. ":
            action = "numbered"
        elif text == "> ":
            action = "quote"
        if action is None:
            return

        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        cursor.removeSelectedText()
        self.setTextCursor(cursor)
        if action == "heading":
            self.set_heading(level)
        elif action == "bullet":
            self.toggle_bullet_list()
        elif action == "numbered":
            self.toggle_numbered_list()
        else:
            self.toggle_blockquote()
        cursor.endEditBlock()
        self._input_rule_just_applied = True

    def _apply_inline_input_rule(self) -> None:
        if self._is_code_block():
            return
        cursor = self.textCursor()
        block = cursor.block()
        before_cursor = block.text()[: cursor.position() - block.position()]
        for pattern, kind in self._INLINE_RULES:
            match = pattern.search(before_cursor)
            if match is None:
                continue
            start = block.position() + match.start()
            end = block.position() + match.end()
            inner = match.group(1)
            replacement = QTextCursor(self.document())
            replacement.setPosition(start)
            replacement.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            replacement.beginEditBlock()
            replacement.insertText(inner)
            replacement.setPosition(start)
            replacement.setPosition(start + len(inner), QTextCursor.MoveMode.KeepAnchor)
            char_format = QTextCharFormat()
            if kind == "bold":
                char_format.setFontWeight(QFont.Weight.Bold)
            elif kind == "italic":
                char_format.setFontItalic(True)
            elif kind == "strike":
                char_format.setFontStrikeOut(True)
            else:
                char_format.setFontFixedPitch(True)
                char_format.setFontFamilies(list(CODE_FONT_FAMILIES))
            replacement.mergeCharFormat(char_format)
            replacement.clearSelection()
            replacement.setPosition(start + len(inner))
            replacement.endEditBlock()
            self.setTextCursor(replacement)
            self.setCurrentCharFormat(QTextCharFormat())
            self._input_rule_just_applied = True
            return

    def _convert_code_fence(self, cursor: QTextCursor, fence: str, *, closing: bool) -> None:
        cursor.beginEditBlock()
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cursor.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        block_format = QTextBlockFormat()
        if not closing:
            block_format.setProperty(QTextFormat.Property.BlockCodeFence, fence)
            block_format.setProperty(QTextFormat.Property.BlockCodeLanguage, "")
            set_code_block_padding(block_format, True)
        cursor.setBlockFormat(block_format)
        cursor.setCharFormat(QTextCharFormat())
        self.setCurrentCharFormat(QTextCharFormat())
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        self._markdown_highlighter.rehighlightBlock(cursor.block())
        self._refresh_code_block_backgrounds()
        self._input_rule_just_applied = True

    def _convert_marker_to_horizontal_rule(self) -> None:
        cursor = self.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        cursor.removeSelectedText()
        block_format = cursor.blockFormat()
        block_format.setProperty(
            QTextFormat.Property.BlockTrailingHorizontalRulerWidth,
            1,
        )
        cursor.setBlockFormat(block_format)
        cursor.insertBlock(QTextBlockFormat())
        cursor.endEditBlock()
        self.setTextCursor(cursor)
        self._input_rule_just_applied = True

    def _move_in_table(self, *, backwards: bool) -> bool:
        cursor = self.textCursor()
        table = cursor.currentTable()
        if table is None:
            return False
        cell = table.cellAt(cursor)
        index = cell.row() * table.columns() + cell.column()
        if backwards:
            if index == 0:
                return False
            index -= 1
        else:
            index += 1
            if index == table.rows() * table.columns():
                cursor.beginEditBlock()
                table.appendRows(1)
                style_tables(self.document())
                cursor.endEditBlock()
        row, column = divmod(index, table.columns())
        self.setTextCursor(table.cellAt(row, column).firstCursorPosition())
        return True
