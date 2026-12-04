from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QMenu, QToolBar

from nickel.main_window import MainWindow
from nickel.recovery import RecoveryService
from nickel.theme import THEME_CHOICES


@pytest.fixture
def window(qtbot, tmp_path: Path, monkeypatch):  # type: ignore[no-untyped-def]
    settings = QSettings(str(tmp_path / "navigation.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr("nickel.main_window.QSettings", lambda: settings)
    monkeypatch.setattr(MainWindow, "_offer_recovery", lambda self: None)
    widget = MainWindow()
    widget.recovery_service = RecoveryService(tmp_path / "recovery")

    def discard_changes(closing: MainWindow) -> None:
        closing.session.saved_markdown = closing.session.current_markdown

    qtbot.addWidget(widget, before_close_func=discard_changes)
    widget.show()
    return widget


def test_outline_hierarchy_and_keyboard_navigation(window, qtbot) -> None:  # type: ignore[no-untyped-def]
    window.editor.set_markdown(
        "# First\n\nIntro\n\n### Nested\n\nBody\n\n## یک ایده\n\nText\n\n# Last\n"
    )
    markdown = window.editor.markdown()
    window.outline_button.setFocus()
    qtbot.keyClick(window.outline_button, Qt.Key.Key_Space)
    assert window.outline_dock.isVisible()
    assert window.outline_button.isChecked()
    assert not window.write_button.isChecked()
    tree = window.outline_tree
    assert tree.topLevelItemCount() == 2
    first = tree.topLevelItem(0)
    assert first.text(0) == "First"
    assert first.childCount() == 2
    assert first.child(0).text(0) == "Nested"
    assert first.child(1).text(0) == "یک ایده"
    target = first.child(1)
    tree.setCurrentItem(target)
    tree.setFocus()
    qtbot.keyClick(tree, Qt.Key.Key_Return)
    assert window.editor.textCursor().block().text() == "یک ایده"
    assert window.editor.markdown() == markdown
    window.write_button.click()
    assert not window.outline_dock.isVisible()
    assert not window.outline_button.isChecked()
    assert window.write_button.isChecked()


def test_outline_tracks_edits_and_undo_without_stale_positions(window, qtbot) -> None:  # type: ignore[no-untyped-def]
    window.editor.set_markdown("Body\n\n# Target\n\nMore text\n")
    window.outline_button.click()
    target = window.outline_tree.topLevelItem(0)
    cursor = window.editor.textCursor()
    cursor.movePosition(QTextCursor.MoveOperation.Start)
    window.editor.setTextCursor(cursor)
    window.editor.insertPlainText("Text inserted before the heading. ")
    # Navigate before the debounced refresh. The stored cursor must follow the edit.
    window._navigate_to_heading(target, 0)
    assert window.editor.textCursor().block().text() == "Target"
    window.editor.undo()
    qtbot.waitUntil(lambda: not window.outline_timer.isActive())
    assert window.outline_tree.topLevelItem(0).text(0) == "Target"
    window.editor.set_markdown("Just a paragraph.")
    qtbot.waitUntil(lambda: not window.outline_timer.isActive())
    assert window.outline_tree.topLevelItemCount() == 0
    assert "Add a heading" in window.outline_hint.text()


def test_palette_cards_apply_and_follow_theme_changes(window) -> None:  # type: ignore[no-untyped-def]
    window.show_appearance()
    dialog = window.appearance_dialog
    assert dialog is not None
    assert list(dialog.theme_cards) == [key for key, _label in THEME_CHOICES]
    assert dialog.preview_persian.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert dialog.preview_persian.alignment() & Qt.AlignmentFlag.AlignRight
    dialog.theme_cards["dark"].click()
    assert window.theme_preference == "dark"
    assert window.settings.value("appearance/theme") == "dark"
    assert dialog.theme_combo.currentData() == "dark"
    assert dialog.theme_cards["dark"].isChecked()
    window.set_theme("everforest")
    assert dialog.theme_cards["everforest"].isChecked()
    assert not dialog.theme_cards["dark"].isChecked()
    window.set_theme("system")
    assert dialog.theme_cards["system"].isChecked()
    dialog.theme_cards["system"].click()
    assert dialog.theme_cards["system"].isChecked()


def test_versions_rail_follows_context_and_close_action(window) -> None:  # type: ignore[no-untyped-def]
    window.editor.set_markdown("A thought worth revisiting.")
    window.versions_button.click()
    assert window.alternatives_bar.isVisible()
    assert window.versions_button.isChecked()
    assert window.editor.toPlainText().strip() == "A thought worth revisiting."
    window.close_alternatives_button.click()
    assert not window.versions_button.isChecked()
    window.versions_button.click()
    assert window.alternatives_bar.isVisible()
    assert window.versions_button.isChecked()


def test_grouped_formatting_actions_keep_menus_for_toolbar_overflow(window) -> None:  # type: ignore[no-untyped-def]
    toolbar = window.findChild(QToolBar, "formattingToolbar")
    groups = {action.text(): action.menu() for action in toolbar.actions() if action.menu()}
    for label in ("Paragraph style", "Paragraph alignment", "Text direction", "Insert"):
        assert isinstance(groups[label], QMenu)
        assert groups[label].actions()


def test_table_alignment_moves_the_table_and_survives_reload(window, qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = window.editor
    window.resize(760, 520)
    editor.set_markdown("| Name | Status |\n|---:|:---:|\n| Alpha | Ready |\n")
    document = editor.document()
    table = document.rootFrame().childFrames()[0]
    editor.setTextCursor(table.firstCursorPosition())
    cell_alignment = editor.textCursor().blockFormat().alignment()
    layout = document.documentLayout()
    left = layout.frameBoundingRect(table).x()
    center_action = window.action_registry["table.align_center"]
    center_action.trigger()
    assert center_action.isChecked()
    center = layout.frameBoundingRect(table).x()
    table_menu = window.table_menu_action.menu()
    assert window.table_menu_action.isVisible()
    assert table_menu is not None
    right_action = window.action_registry["table.align_right"]
    assert right_action in table_menu.actions() and right_action.isEnabled()
    right_action.trigger()
    assert left < center < layout.frameBoundingRect(table).x()
    assert editor.textCursor().blockFormat().alignment() == cell_alignment

    editor.undo()
    assert center_action.isChecked()
    editor.redo()
    saved = editor.markdown()
    editor.set_markdown(saved)
    table = document.rootFrame().childFrames()[0]
    assert "|Name" in saved
    assert table.format().alignment() == Qt.AlignmentFlag.AlignRight
    ready = document.find("Ready")
    assert ready.blockFormat().alignment() & Qt.AlignmentFlag.AlignHCenter
    printed = window.pdf_exporter._print_document(saved, "Table")
    assert printed.rootFrame().childFrames()[0].format().toTableFormat().alignment() == (
        Qt.AlignmentFlag.AlignRight
    )


def test_find_counts_matches_navigates_and_clears_highlights(window, qtbot) -> None:  # type: ignore[no-untyped-def]
    editor = window.editor
    editor.set_markdown("First spot. Another spot.")
    window.show_find()
    window.find_input.setText("spot")
    assert window.find_count.text() == "2 matches"
    assert len(editor.extraSelections()) == 2
    qtbot.keyClick(window.find_input, Qt.Key.Key_Return)
    assert window.find_count.text() == "1 of 2"
    qtbot.keyClick(window.find_input, Qt.Key.Key_Return, Qt.KeyboardModifier.ShiftModifier)
    assert window.find_count.text() == "2 of 2"
    qtbot.keyClick(window.find_input, Qt.Key.Key_Escape)
    assert not window.find_bar.isVisible()
    assert not editor.extraSelections()
