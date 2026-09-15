from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QMarginsF
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QPageLayout,
    QPageSize,
    QTextBlock,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtPrintSupport import QPrinter

from nickel import text_layout
from nickel.tables import style_tables
from nickel.typography import (
    ARABIC_FONT_FAMILY,
    BODY_FONT_FAMILIES,
    CODE_FONT_FAMILIES,
    CODE_FONT_SCALE,
    HEADING_SCALES,
)


class PdfExportError(RuntimeError):
    pass


class PdfExporter:
    """Render Markdown into a clean, searchable A4 PDF."""

    EDITOR_FONTS = BODY_FONT_FAMILIES
    PDF_FONTS = BODY_FONT_FAMILIES
    CODE_FONTS = CODE_FONT_FAMILIES

    @classmethod
    def _preferred_font(cls, candidates: tuple[str, ...]) -> str:
        installed = set(QFontDatabase.families())
        return next((family for family in candidates if family in installed), "Sans Serif")

    @classmethod
    def preferred_editor_font(cls) -> str:
        return cls._preferred_font(cls.EDITOR_FONTS)

    @classmethod
    def preferred_pdf_font(cls) -> str:
        return cls._preferred_font(cls.PDF_FONTS)

    @classmethod
    def preferred_code_font(cls) -> str:
        return cls._preferred_font(cls.CODE_FONTS)

    def export(self, markdown: str, destination: Path) -> None:
        destination = destination.expanduser().resolve()
        document = self._print_document(markdown, destination.stem)
        self._write_pdf(document, destination)

    def export_document(self, source: QTextDocument, destination: Path) -> None:
        """Export an existing rich-text document without a Markdown round-trip.

        Adjacent bold and italic spans can serialize to ambiguous Markdown,
        particularly within right-to-left words. Cloning the editor document
        preserves the exact QTextCharFormat ranges while keeping PDF-specific
        styling isolated from the live editor.
        """

        destination = destination.expanduser().resolve()
        document = self._print_source_document(source, destination.stem)
        self._write_pdf(document, destination)

    @staticmethod
    def _write_pdf(document: QTextDocument, destination: Path) -> None:

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setFontEmbeddingEnabled(True)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(str(destination))
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        printer.setPageMargins(
            QMarginsF(18.0, 18.0, 18.0, 18.0),
            QPageLayout.Unit.Millimeter,
        )
        printer.setDocName(destination.stem)
        printer.setCreator("Nickel")

        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            document.print_(printer)
        except Exception as exc:  # Qt can surface platform print-engine exceptions.
            raise PdfExportError(f"Could not export PDF: {exc}") from exc
        if not destination.exists() or destination.stat().st_size == 0:
            raise PdfExportError("Qt did not create the PDF file")

    def _print_document(self, markdown: str, title: str) -> QTextDocument:
        document = QTextDocument()
        self._configure_document(document, title)
        text_layout.set_markdown(document, markdown)
        self._style_document(document)
        return document

    def _print_source_document(
        self,
        source: QTextDocument,
        title: str,
    ) -> QTextDocument:
        document = source.clone()
        self._configure_document(document, title)
        self._style_document(document)
        return document

    def _configure_document(self, document: QTextDocument, title: str) -> None:
        font = QFont(self.preferred_pdf_font(), 11)
        font.setFamilies(list(self.PDF_FONTS))
        font.setStyleStrategy(QFont.StyleStrategy.PreferAntialias)
        document.setDefaultFont(font)
        document.setDocumentMargin(0)
        document.setMetaInformation(QTextDocument.MetaInformation.DocumentTitle, title)

    def _style_document(self, document: QTextDocument) -> None:
        code_font = QFont(self.preferred_code_font(), 10)
        code_font.setPointSizeF(document.defaultFont().pointSizeF() * CODE_FONT_SCALE)
        code_font.setFamilies(list(self.CODE_FONTS))
        code_font.setFixedPitch(True)
        code_background = QColor(128, 128, 128, 24)
        block = document.begin()
        while block.isValid():
            cursor = QTextCursor(block)
            block_format = block.blockFormat()
            heading = block_format.headingLevel()
            is_code_block = block_format.hasProperty(
                QTextFormat.Property.BlockCodeFence
            )
            if heading:
                block_format.setTopMargin(18 if heading <= 2 else 12)
                block_format.setBottomMargin(6)
                block_format.setPageBreakPolicy(
                    QTextFormat.PageBreakFlag.PageBreak_Auto
                )
            elif is_code_block:
                # Markdown code disables wrapping for horizontal scrolling.
                # Printed lines must wrap to stay inside the page instead.
                block_format.setNonBreakableLines(False)
                previous = block.previous()
                following = block.next()
                block_format.setTopMargin(
                    6 if not self._is_code_block(previous) else 0
                )
                block_format.setBottomMargin(
                    8 if not self._is_code_block(following) else 0
                )
                block_format.setLeftMargin(18)
                block_format.setRightMargin(18)
                block_format.setTextIndent(0)
                block_format.setLineHeight(
                    115, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value
                )
                block_format.setBackground(code_background)
            elif block_format.intProperty(QTextFormat.Property.BlockQuoteLevel):
                block_format.setLeftMargin(18)
                block_format.setRightMargin(8)
                block_format.setTopMargin(4)
                block_format.setBottomMargin(4)
            else:
                block_format.setBottomMargin(7)
            cursor.setBlockFormat(block_format)
            if is_code_block:
                cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
                code_format = QTextCharFormat()
                code_format.setFont(code_font)
                cursor.mergeCharFormat(code_format)
            else:
                self._style_inline_code(block, code_font, code_background)
            if 1 <= heading <= len(HEADING_SCALES):
                # Editor heading sizes live in a syntax highlighter and are not
                # cloned. Apply print sizes explicitly, including inline code.
                heading_format = QTextCharFormat()
                heading_format.setFontPointSize(
                    document.defaultFont().pointSizeF() * HEADING_SCALES[heading - 1]
                )
                heading_format.setFontWeight(QFont.Weight.Bold)
                cursor.setPosition(block.position())
                cursor.setPosition(
                    block.position() + block.length() - 1,
                    QTextCursor.MoveMode.KeepAnchor,
                )
                cursor.mergeCharFormat(heading_format)
            block = block.next()

        self._style_font_families(document)
        text_layout.style_lists(document)
        style_tables(document, for_print=True)

    def _style_font_families(self, document: QTextDocument) -> None:
        # Override families inherited from pasted text without disturbing weight,
        # italics or heading sizes. Explicit Arabic runs also avoid platform PDF
        # fallback issues with glyph-to-Unicode mapping.
        ranges: list[tuple[int, int, list[str]]] = []
        block = document.begin()
        while block.isValid():
            iterator = block.begin()
            while not iterator.atEnd():
                fragment = iterator.fragment()
                if fragment.isValid():
                    families = self.CODE_FONTS if (
                        self._is_code_block(block) or fragment.charFormat().fontFixedPitch()
                    ) else self.PDF_FONTS
                    ranges.append((fragment.position(), fragment.length(), list(families)))
                    for match in re.finditer(
                        r"[\u0600-\u06ff\u0750-\u077f\u0870-\u089f"
                        r"\u08a0-\u08ff\ufb50-\ufdff\ufe70-\ufeff]+", fragment.text()
                    ):
                        start = len(fragment.text()[:match.start()].encode("utf-16-le")) // 2
                        length = len(match.group().encode("utf-16-le")) // 2
                        ranges.append((fragment.position() + start, length, [ARABIC_FONT_FAMILY]))
                iterator += 1
            block = block.next()
        for start, length, run_families in ranges:
            cursor = QTextCursor(document)
            cursor.setPosition(start)
            cursor.setPosition(start + length, QTextCursor.MoveMode.KeepAnchor)
            char_format = QTextCharFormat()
            char_format.setFontFamilies(run_families)
            cursor.mergeCharFormat(char_format)

    @staticmethod
    def _is_code_block(block: QTextBlock) -> bool:
        return block.isValid() and block.blockFormat().hasProperty(
            QTextFormat.Property.BlockCodeFence
        )

    @staticmethod
    def _style_inline_code(
        block: QTextBlock,
        code_font: QFont,
        background: QColor,
    ) -> None:
        ranges: list[tuple[int, int]] = []
        iterator = block.begin()
        while not iterator.atEnd():
            fragment = iterator.fragment()
            if fragment.isValid() and fragment.charFormat().fontFixedPitch():
                ranges.append((fragment.position(), fragment.length()))
            iterator += 1

        for start, length in ranges:
            cursor = QTextCursor(block.document())
            cursor.setPosition(start)
            cursor.setPosition(start + length, QTextCursor.MoveMode.KeepAnchor)
            code_format = QTextCharFormat()
            code_format.setFont(code_font)
            code_format.setBackground(background)
            cursor.mergeCharFormat(code_format)
