import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QMimeData, Qt
from PySide6.QtGui import QColor, QFont, QTextCursor, QTextDocument

from nickel.editor import MarkdownEditor
from nickel.typography import BODY_FONT_FAMILY, CODE_FONT_FAMILY


@pytest.mark.parametrize("paste", [False, True])
def test_long_code_wraps_without_scrolling_prose_sideways(
    qtbot, qapp, paste: bool,
) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.resize(500, 400)
    editor.show()
    code = "    client[API client / future storefront] --> api[Django REST Framework]"
    markdown = f"# Architecture\n\n```mermaid\nflowchart LR\n{code}\n```\n\nFollowing prose.\n"
    reference = QTextDocument()
    reference.setMarkdown(markdown, QTextDocument.MarkdownFeature.MarkdownDialectGitHub)
    if paste:
        clipboard = QMimeData()
        clipboard.setText(markdown)
        editor.insertFromMimeData(clipboard)
    else:
        editor.set_markdown(markdown)

    for width, size in ((500, 12), (350, 24)):
        editor.resize(width, 400)
        editor.configure_typography(QFont("Sans Serif", size))
        qapp.processEvents()
        assert editor.horizontalScrollBar().maximum() == 0
        assert editor.horizontalScrollBar().value() == 0
        block = editor.document().begin().next().next()
        assert block.text() == code
        assert block.layout().lineCount() > 1
        last_line = block.layout().lineAt(block.layout().lineCount() - 1)
        assert last_line.textStart() + last_line.textLength() == block.length() - 1
        assert block.layout().lineAt(0).x() > 0
        assert last_line.x() > 0
        assert editor.markdown() == reference.toMarkdown(
            QTextDocument.MarkdownFeature.MarkdownDialectGitHub
        )

    if paste:
        editor.undo()
        assert editor.toPlainText() == ""
        editor.redo()
        qapp.processEvents()
        assert editor.horizontalScrollBar().maximum() == 0
        assert code in editor.markdown()
    else:
        assert not editor.document().isModified()
        assert not editor.document().isUndoAvailable()


def test_plain_text_stays_proportional_with_monospace_application_font(
    qtbot, qapp
) -> None:  # type: ignore[no-untyped-def]
    original_font = QFont(qapp.font())
    fixed_font = QFont(CODE_FONT_FAMILY, 10)
    fixed_font.setFixedPitch(True)
    qapp.setFont(fixed_font)

    try:
        editor = MarkdownEditor()
        qtbot.addWidget(editor)
        editor.set_markdown("Plain text")

        assert editor.document().defaultFont().families()[0] == BODY_FONT_FAMILY
        assert not editor.document().defaultFont().fixedPitch()
        assert editor.markdown().lstrip().startswith("Plain text")
    finally:
        qapp.setFont(original_font)


def test_heading_two_command_serializes_to_markdown(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("Fast writing")

    editor.set_heading(2)

    assert editor.markdown().lstrip().startswith("## Fast writing")


def test_heading_levels_have_distinct_visual_sizes(
    qtbot, qapp
) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.configure_typography(QFont("Sans Serif", 12))

    rendered_sizes: list[float] = []
    for level in range(1, 7):
        editor.set_markdown("Heading")
        editor.set_heading(level)
        qapp.processEvents()
        formats = editor.document().begin().layout().formats()
        assert formats
        rendered_sizes.append(formats[0].format.fontPointSize())

    assert rendered_sizes == sorted(rendered_sizes, reverse=True)
    assert len(set(rendered_sizes)) == 6


def test_bold_command_formats_selection(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("fast")
    cursor = editor.textCursor()
    cursor.select(QTextCursor.SelectionType.Document)
    editor.setTextCursor(cursor)

    editor.toggle_bold()

    assert "**fast**" in editor.markdown()


def test_heading_input_rule_and_immediate_backspace(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.show()
    editor.setFocus()

    qtbot.keyClicks(editor, "## ")
    assert editor.textCursor().blockFormat().headingLevel() == 2

    qtbot.keyClick(editor, Qt.Key.Key_Backspace)
    assert editor.toPlainText() == "## "


@pytest.mark.parametrize(
    ("typed", "state_key"),
    [
        ("- ", "format.bullet_list"),
        ("1. ", "format.numbered_list"),
        ("> ", "format.blockquote"),
    ],
)
def test_block_input_rules(qtbot, typed: str, state_key: str) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.show()
    editor.setFocus()

    qtbot.keyClicks(editor, typed)

    assert editor.format_state()[state_key]


@pytest.mark.parametrize(
    ("typed", "expected"),
    [
        ("**fast**", "**fast**"),
        ("*fast*", "*fast*"),
        ("~~fast~~", "~~fast~~"),
        ("`fast`", "`fast`"),
    ],
)
def test_inline_input_rules(qtbot, typed: str, expected: str) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.show()
    editor.setFocus()

    qtbot.keyClicks(editor, typed)

    assert expected in editor.markdown()


def test_code_fence_input_rule(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.show()
    editor.setFocus()

    qtbot.keyClicks(editor, "```")
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.keyClicks(editor, "print('fast')")

    assert "```\nprint('fast')\n```" in editor.markdown()


def test_code_uses_cascadia_mono_and_translucent_rectangles(
    qtbot, qapp
) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    background = QColor(96, 96, 96, 32)
    editor.set_code_background(background)
    editor.set_markdown("Plain `inline` text\n\n```python\nprint('fast')\n```\n")
    editor.show()
    qapp.processEvents()

    inline_formats = editor.document().begin().layout().formats()
    assert any(
        CODE_FONT_FAMILY in item.format.fontFamilies()
        and item.format.background().color() == background
        for item in inline_formats
    )

    code_block = editor.document().begin().next()
    block_formats = code_block.layout().formats()
    assert any(CODE_FONT_FAMILY in item.format.fontFamilies() for item in block_formats)

    bounds = editor.document().documentLayout().blockBoundingRect(code_block)
    image = editor.viewport().grab().toImage()
    scale = image.devicePixelRatio()
    y = round(bounds.center().y() * scale)
    x = round((bounds.left() + 6) * scale)
    assert image.pixelColor(x, y) != image.pixelColor(0, y)
    assert "`inline`" in editor.markdown()
    assert "```python\nprint('fast')\n```" in editor.markdown()


def test_fences_keep_typed_and_pasted_code_literal(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("Introduction")
    editor.moveCursor(QTextCursor.MoveOperation.End)
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.keyClicks(editor, "```")
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.keyClicks(editor, "---")
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    clipboard = QMimeData()
    clipboard.setText("# comment\n**literal**")
    editor.insertFromMimeData(clipboard)
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.keyClicks(editor, "```")
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.keyClicks(editor, "After the code.")
    assert editor.markdown().strip() == (
        "Introduction\n\n```\n---\n# comment\n**literal**\n```\nAfter the code."
    )
    assert editor.textCursor().blockFormat().leftMargin() == 0


@pytest.mark.parametrize("paste", [False, True])
def test_table_after_code_keeps_its_header_and_fence(
    qtbot, paste: bool,
) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    markdown = "```py\nprint('token')\n```\n\n| Stage | Status |\n|---|---|\n| Done | Ready |\n"
    if paste:
        clipboard = QMimeData()
        clipboard.setText(markdown)
        editor.insertFromMimeData(clipboard)
    else:
        editor.set_markdown(markdown)
    saved = editor.markdown()
    assert "```py\nprint('token')\n```\n\n|Stage" in saved
    editor.set_markdown(saved)
    table = editor.document().rootFrame().childFrames()[0]
    assert table.firstCursorPosition().block().text() == "Stage"
    assert editor.markdown() == saved


def test_insert_table_and_tab_at_last_cell_adds_row(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.insert_table()
    table = editor.textCursor().currentTable()
    assert table is not None
    assert (table.rows(), table.columns()) == (3, 3)
    original = editor.document().toHtml()

    editor.setTextCursor(table.cellAt(2, 2).firstCursorPosition())
    qtbot.keyClick(editor, Qt.Key.Key_Tab)

    assert table.rows() == 4
    assert "|Column 1|Column 2|Column 3|" in editor.markdown()
    assert "|--------|--------|--------|" in editor.markdown()
    editor.undo()
    assert table.rows() == 3
    assert editor.document().toHtml() == original
    editor.redo()
    assert table.rows() == 4


def test_horizontal_rule_preserves_existing_paragraph(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("before")

    editor.insert_horizontal_rule()

    markdown = editor.markdown()
    assert markdown.startswith("before\n\n")
    assert markdown.count("- - -") == 1


def test_pasting_markdown_renders_document_and_is_undoable(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    clipboard = QMimeData()
    clipboard.setText(
        "# Admin authentication and management API\n\n"
        "Uses the `amazing_admin_session` cookie.\n\n"
        "## Runtime configuration\n\n"
        "| Variable | Required/default | Purpose |\n"
        "|---|---|---|\n"
        "| `DATABASE_URL` | required | PostgreSQL connection. |\n"
    )

    editor.insertFromMimeData(clipboard)

    assert editor.document().begin().blockFormat().headingLevel() == 1
    assert editor.document().begin().next().next().blockFormat().headingLevel() == 2
    assert editor.document().rootFrame().childFrames()
    assert "# Admin authentication and management API" in editor.markdown()
    assert "|`DATABASE_URL`" in editor.markdown()
    assert "# Admin" not in editor.toPlainText()

    editor.undo()
    assert editor.toPlainText() == ""


def test_plain_text_pasted_inside_paragraph_is_not_reinterpreted(qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = MarkdownEditor()
    qtbot.addWidget(editor)
    editor.set_markdown("Prefix:")
    cursor = editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.End)
    editor.setTextCursor(cursor)
    clipboard = QMimeData()
    clipboard.setText(" **literal**")

    editor.insertFromMimeData(clipboard)

    assert editor.toPlainText() == "Prefix: **literal**"
