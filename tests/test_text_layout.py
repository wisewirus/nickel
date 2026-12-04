import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QFont, QTextCursor, QTextDocument, QTextLayout, QTextOption
from PySide6.QtWidgets import QMenu, QToolBar

from nickel import alternatives
from nickel.editor import MarkdownEditor
from nickel.main_window import MainWindow
from nickel.pdf_export import PdfExporter
from nickel.recovery import RecoveryService


@pytest.mark.parametrize("text", [
    "فارسی English متن",
    "English فارسی text",
    "فارسی \u2066abc: 123!\u2069 تست",
])
@pytest.mark.parametrize("key", [Qt.Key_Left, Qt.Key_Right])
@pytest.mark.parametrize("modifiers", [Qt.NoModifier, Qt.ShiftModifier])
def test_arrow_keys_move_visually_in_mixed_text(qtbot, qapp, text, key, modifiers):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.resize(900, 250)
    editor.set_markdown(text)
    editor.show()
    qapp.processEvents()
    original = editor.markdown()
    moved = False
    for position in range(editor.document().characterCount()):
        cursor = editor.textCursor()
        cursor.setPosition(position)
        editor.setTextCursor(cursor)
        before = editor.cursorRect()
        qtbot.keyClick(editor, key, modifiers)
        after = editor.cursorRect()
        assert after.y() == before.y()
        if key == Qt.Key_Right:
            assert after.x() >= before.x()
        else:
            assert after.x() <= before.x()
        moved |= after.x() != before.x()
        if modifiers == Qt.ShiftModifier:
            assert editor.textCursor().anchor() == position
    assert moved
    assert editor.markdown() == original


@pytest.mark.parametrize("source", ["load", "command", "paste"])
def test_persian_list_marker_has_period_before_number_visually(qtbot, source):
    from PySide6.QtCore import QMimeData

    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    if source == "command":
        editor.set_markdown("فارسی")
        editor.toggle_numbered_list()
    elif source == "paste":
        mime = QMimeData()
        mime.setText("1. فارسی")
        editor.insertFromMimeData(mime)
    else:
        editor.set_markdown("1. فارسی")
    block = editor.document().begin()
    marker = block.textList().itemText(block)
    layout = QTextLayout(marker)
    option = QTextOption()
    option.setTextDirection(block.textDirection())
    layout.setTextOption(option)
    layout.beginLayout()
    line = layout.createLine()
    layout.endLayout()
    assert line.cursorToX(marker.index("."))[0] < line.cursorToX(marker.index("1"))[0]
    reference = QTextDocument()
    reference.setMarkdown("1. فارسی")
    assert editor.markdown() == reference.toMarkdown()
    assert "\u200e" not in editor.active_markdown()


@pytest.mark.parametrize("alignment", [Qt.AlignLeft, Qt.AlignHCenter, Qt.AlignRight])
def test_alignment_is_physical_and_survives_save_undo_and_pdf(qtbot, qapp, alignment):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.resize(600, 250)
    editor.set_markdown("فارسی")
    editor.show()
    editor.set_text_alignment(alignment)
    qapp.processEvents()
    rect = editor.document().begin().layout().lineAt(0).naturalTextRect()
    if alignment == Qt.AlignLeft:
        assert rect.left() < 20
    elif alignment == Qt.AlignHCenter:
        assert abs(rect.center().x() - editor.viewport().width() / 2) < 20
    else:
        assert rect.right() > editor.viewport().width() - 20
    saved = editor.markdown()
    editor.undo()
    assert not editor.textCursor().blockFormat().alignment() & Qt.AlignAbsolute
    editor.redo()
    assert editor.markdown() == saved
    editor.set_markdown(saved)
    expected = alignment if alignment == Qt.AlignHCenter else alignment | Qt.AlignAbsolute
    assert editor.textCursor().blockFormat().alignment() == expected
    assert not editor.document().isModified()
    for document in (
        PdfExporter()._print_document(saved, "Layout"),
        PdfExporter()._print_source_document(editor.document(), "Layout"),
    ):
        assert document.begin().blockFormat().alignment() == expected


@pytest.mark.parametrize("backwards", [False, True])
def test_phrase_direction_preserves_styles_selection_and_undo(qtbot, backwards):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("فارسی **abc 😀 123** تست")
    before = editor.markdown()
    cursor = editor.document().find("abc 😀 123")
    if backwards:
        start, end = cursor.selectionStart(), cursor.selectionEnd()
        cursor.setPosition(end)
        cursor.setPosition(start, QTextCursor.KeepAnchor)
    editor.setTextCursor(cursor)
    for direction, marker in ((Qt.LeftToRight, "\u2066"), (Qt.RightToLeft, "\u2067")):
        editor.set_text_direction(direction)
        assert editor.toPlainText() == f"فارسی {marker}abc 😀 123\u2069 تست"
        assert editor.textCursor().selectedText() == "abc 😀 123"
        assert editor.document().find("abc").charFormat().fontWeight() == QFont.Bold
        assert editor.textCursor().blockFormat().layoutDirection() == Qt.LayoutDirectionAuto
    editor.set_text_direction(Qt.LayoutDirectionAuto)
    assert editor.markdown() == before
    editor.undo()
    assert "\u2067abc 😀 123\u2069" in editor.toPlainText()
    editor.undo()
    assert "\u2066abc 😀 123\u2069" in editor.toPlainText()
    editor.undo()
    assert editor.markdown() == before


@pytest.mark.parametrize("alignment", [Qt.AlignLeft, Qt.AlignHCenter, Qt.AlignRight,
                                       Qt.AlignHCenter | Qt.AlignAbsolute])
def test_alignment_can_be_copied_as_odf_without_warnings(qtbot, qtlog, alignment):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("فارسی English")
    if alignment == Qt.AlignHCenter | Qt.AlignAbsolute:
        # Reopen a file written before the redundant flag was removed.
        cursor = editor.textCursor()
        fmt = cursor.blockFormat()
        fmt.setAlignment(alignment)
        cursor.setBlockFormat(fmt)
        editor.set_markdown(editor.markdown())
        assert editor.textCursor().blockFormat().alignment() == Qt.AlignHCenter
    else:
        editor.set_text_alignment(alignment)
    editor.selectAll()
    mime = editor.createMimeDataFromSelection()
    assert not mime.data("application/vnd.oasis.opendocument.text").isEmpty()
    assert not any("unsupported paragraph alignment" in record.message for record in qtlog.records)


def test_ltr_phrase_keeps_english_and_punctuation_together(qtbot, qapp):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.resize(600, 200)
    editor.set_markdown("فارسی abc: 123! تست")
    editor.show()
    editor.setTextCursor(editor.document().find("abc: 123!"))
    editor.set_text_direction(Qt.LeftToRight)
    qapp.processEvents()
    cursor = editor.textCursor()
    line = cursor.block().layout().lineAt(0)
    positions = [line.cursorToX(i)[0]
                 for i in range(cursor.selectionStart() + 1, cursor.selectionEnd())]
    assert positions == sorted(positions)
    saved = editor.markdown()
    editor.set_markdown(saved)
    assert "\u2066abc: 123!\u2069" in editor.toPlainText()


def test_multiblock_direction_and_alignment_keep_block_styles(qtbot):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("## فارسی\n\n1. English فارسی\n2. متن")
    editor.selectAll()
    editor.set_text_alignment(Qt.AlignRight)
    editor.set_text_direction(Qt.RightToLeft)
    assert editor.document().begin().blockFormat().headingLevel() == 2
    assert editor.document().begin().next().textList().count() == 2
    block = editor.document().begin()
    while block.isValid():
        assert block.text().startswith("\u2067")
        assert block.text().endswith("\u2069")
        block = block.next()
    editor.set_text_direction(Qt.LeftToRight)
    assert editor.toPlainText().count("\u2066") == 3
    assert "\u2067" not in editor.toPlainText()
    editor.set_text_direction(Qt.LayoutDirectionAuto)
    assert "\u2066" not in editor.toPlainText()
    assert "\u2069" not in editor.toPlainText()
    saved = editor.markdown()
    editor.set_markdown(saved)
    block = editor.document().begin()
    while block.isValid():
        assert block.blockFormat().alignment() == Qt.AlignRight | Qt.AlignAbsolute
        block = block.next()


def test_paragraph_direction_survives_save_and_pdf(qtbot):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("English فارسی")
    editor.set_text_direction(Qt.RightToLeft)
    saved = editor.markdown()
    editor.set_markdown(saved)
    assert editor.document().begin().textDirection() == Qt.RightToLeft
    for document in (
        PdfExporter()._print_document(saved, "Layout"),
        PdfExporter()._print_source_document(editor.document(), "Layout"),
    ):
        assert document.begin().textDirection() == Qt.RightToLeft
    editor.set_text_direction(Qt.LayoutDirectionAuto)
    assert editor.document().begin().textDirection() == Qt.LeftToRight
    assert "wtype:layout" not in editor.markdown()


def test_alternatives_and_duplicate_paragraphs_keep_independent_alignment(qtbot):
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("Same\n\nSame\n\nLast")
    cursor = QTextCursor(editor.document().begin().next())
    editor.setTextCursor(cursor)
    editor.set_text_alignment(Qt.AlignHCenter)
    editor.setTextCursor(alternatives.create(editor.textCursor()))
    editor.set_text_alignment(Qt.AlignRight)
    editor.set_markdown(editor.markdown())
    frame = next(f for f in editor.document().rootFrame().childFrames()
                 if f.frameFormat().hasProperty(alternatives.PROPERTY))
    assert frame.firstCursorPosition().blockFormat().alignment() == Qt.AlignRight | Qt.AlignAbsolute
    alternatives.switch(frame, 0)
    assert frame.firstCursorPosition().blockFormat().alignment() == Qt.AlignHCenter
    assert editor.document().begin().blockFormat().alignment() == Qt.AlignLeft


def test_toolbar_actions_preserve_selection_and_sync(qtbot, tmp_path, monkeypatch):
    settings = QSettings(str(tmp_path / "layout.ini"), QSettings.IniFormat)
    monkeypatch.setattr("nickel.main_window.QSettings", lambda: settings)
    window = MainWindow()
    window.recovery_service = RecoveryService(tmp_path / "recovery")
    qtbot.addWidget(window, before_close_func=lambda _: setattr(
        window.session, "saved_markdown", window.session.current_markdown
    ))
    window.editor.set_markdown("فارسی English تست")
    window.editor.setTextCursor(window.editor.document().find("English"))
    toolbar = window.findChild(QToolBar, "formattingToolbar")
    for command in ("format.align_left", "format.align_center", "format.align_right",
                    "format.direction_ltr", "format.direction_rtl", "format.direction_auto"):
        action = window.action_registry[command]
        assert any(action in menu.actions() for menu in toolbar.findChildren(QMenu))
        action.trigger()
        assert action.isChecked()
        assert window.editor.textCursor().selectedText() == "English"
