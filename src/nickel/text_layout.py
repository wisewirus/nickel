"""Bidirectional list display and Markdown storage for paragraph layout."""

from __future__ import annotations

import base64
import binascii
import json
import re
from collections import defaultdict

from PySide6.QtCore import Qt
from PySide6.QtGui import QTextBlockFormat, QTextCursor, QTextDocument

from nickel.document_service import DocumentError
from nickel.tables import (
    TABLE_ALIGNMENTS,
    append_table_layout,
    fix_imported_table_headers,
    restore_table_layout,
    separate_tables_from_code,
)

DIALECT = QTextDocument.MarkdownFeature.MarkdownDialectGitHub
# This is a file-format identifier, retained for existing WType documents.
_FOOTER = re.compile(r"^\n*<!-- wtype:layout:v1 ([A-Za-z0-9+/=]+) -->\s*\Z", re.MULTILINE)
_TABLE_FOOTER = re.compile(
    r"^\n*<!-- wtype:tables:v1 (\d+:(?:center|right)(?:,\d+:(?:center|right))*) -->\s*\Z",
    re.MULTILINE,
)
_NUMBER_SUFFIX = "\u200e."


def outside_fences(markdown: str) -> str:
    """Mask code fences without changing offsets into the original Markdown."""
    lines = []
    fence = ""
    for line in markdown.splitlines(keepends=True):
        match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if fence:
            lines.append(re.sub(r"[^\r\n]", " ", line))
            if (
                match and match[1][0] == fence[0]
                and len(match[1]) >= len(fence) and not match[2].strip()
            ):
                fence = ""
        elif match:
            fence = match[1]
            lines.append(re.sub(r"[^\r\n]", " ", line))
        else:
            lines.append(line)
    return "".join(lines)


def style_lists(document: QTextDocument) -> None:
    # QTextList.itemText reverses prefix/suffix for RTL blocks. Keep that
    # already-reversed marker LTR so the painter does not reverse it again.
    block = document.begin()
    while block.isValid():
        text_list = block.textList()
        if text_list is not None:
            fmt = text_list.format()
            if fmt.numberSuffix() in ("", "."):
                fmt.setNumberSuffix(_NUMBER_SUFFIX)
                text_list.setFormat(fmt)
        block = block.next()


def to_markdown(document: QTextDocument) -> str:
    entries = []
    occurrences: dict[str, int] = defaultdict(int)
    block = document.begin()
    while block.isValid():
        text = block.text()
        occurrence = occurrences[text]
        occurrences[text] += 1
        fmt = block.blockFormat()
        # Qt gives Markdown table cells a vertical-center flag as well.
        alignment = fmt.alignment() & Qt.AlignmentFlag.AlignHorizontal_Mask
        direction = fmt.layoutDirection()
        if text and (
            alignment & Qt.AlignmentFlag.AlignAbsolute
            or alignment in (Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignRight)
            or direction != Qt.LayoutDirection.LayoutDirectionAuto
        ):
            entries.append([text, occurrence, alignment.value, direction.value])
        block = block.next()
    # Display-only marker changes must never leak into Markdown list syntax.
    clean = document.clone()
    separate_tables_from_code(clean)
    block = clean.begin()
    while block.isValid():
        text_list = block.textList()
        if text_list is not None:
            list_format = text_list.format()
            if list_format.numberSuffix() == _NUMBER_SUFFIX:
                list_format.setNumberSuffix(".")
                text_list.setFormat(list_format)
        block = block.next()
    markdown = append_table_layout(clean.toMarkdown(DIALECT), clean)
    if entries:
        payload = base64.b64encode(json.dumps(entries, ensure_ascii=False).encode()).decode()
        markdown = markdown.rstrip("\n") + f"\n\n<!-- wtype:layout:v1 {payload} -->\n\n"
    return markdown


def set_markdown(document: QTextDocument, markdown: str) -> None:
    entries = []
    searchable = outside_fences(markdown) if "<!-- wtype:" in markdown else markdown
    match = _FOOTER.search(markdown)
    if match and searchable[match.start():match.end()] == match[0]:
        try:
            entries = json.loads(base64.b64decode(match[1], validate=True).decode())
            if not isinstance(entries, list):
                raise ValueError
            for entry in entries:
                if (
                    not isinstance(entry, list) or len(entry) != 4
                    or not isinstance(entry[0], str)
                    or type(entry[1]) is not int or entry[1] < 0
                    or type(entry[2]) is not int or entry[2] not in (1, 2, 4, 8, 17, 18, 20)
                    or type(entry[3]) is not int or entry[3] not in (0, 1, 2)
                ):
                    raise ValueError
        except (ValueError, UnicodeError, binascii.Error) as exc:
            raise DocumentError("The paragraph layout in this file is damaged.") from exc
        markdown = markdown[:match.start()]
    table_match = _TABLE_FOOTER.search(markdown)
    table_layout = {}
    if table_match and searchable[table_match.start():table_match.end()] == table_match[0]:
        table_entries = (entry.split(":") for entry in table_match[1].split(","))
        table_layout = {index: TABLE_ALIGNMENTS[key] for index, key in table_entries}
        markdown = markdown[:table_match.start()]
    document.setMarkdown(markdown, DIALECT)
    fix_imported_table_headers(document)
    restore_table_layout(document, table_layout)
    formats = {(text, occurrence): (alignment, direction)
               for text, occurrence, alignment, direction in entries}
    occurrences: dict[str, int] = defaultdict(int)
    block = document.begin()
    while block.isValid():
        text = block.text()
        value = formats.get((text, occurrences[text]))
        occurrences[text] += 1
        if value is not None:
            fmt = QTextBlockFormat()
            alignment = Qt.AlignmentFlag(value[0])
            # Older Nickel saves marked center alignment absolute. Qt's ODF
            # clipboard writer rejects that redundant flag combination.
            if alignment & Qt.AlignmentFlag.AlignHCenter:
                alignment &= ~Qt.AlignmentFlag.AlignAbsolute
            fmt.setAlignment(alignment)
            fmt.setLayoutDirection(Qt.LayoutDirection(value[1]))
            QTextCursor(block).mergeBlockFormat(fmt)
        block = block.next()
    style_lists(document)
