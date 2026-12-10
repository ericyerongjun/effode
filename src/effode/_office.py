"""Local Word and PowerPoint drafts and paragraph revisions for MCP."""

from collections.abc import Iterator
from importlib import import_module
from io import BytesIO
from itertools import islice
from pathlib import Path
from typing import Any

_Section = tuple[str, str, Path | None]
_EMU = 914400  # Office drawing units per inch


def _open(format: str, path: Path | None = None) -> Any:
    if format == "docx":
        factory = import_module("docx").Document
    elif format == "pptx":
        factory = import_module("pptx").Presentation
    else:
        raise ValueError("Choose docx or pptx")
    return factory(str(path) if path else None)


def _save(document: Any) -> bytes:
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _table(table: Any, prefix: str, *, word: bool) -> Iterator[tuple[str, Any]]:
    seen = set()
    for row_number, row in enumerate(table.rows, 1):
        for column, cell in enumerate(row.cells, 1):
            key = f"{prefix}/r{row_number}c{column}"
            if word:
                # Word repeats the origin cell at each merged grid position.
                if cell._tc not in seen:
                    seen.add(cell._tc)
                    yield from _word(cell, key)
            elif not cell.is_spanned:
                for i, paragraph in enumerate(cell.text_frame.paragraphs, 1):
                    yield f"{key}/p{i}", paragraph


def _word(container: Any, prefix: str) -> Iterator[tuple[str, Any]]:
    for i, block in enumerate(container.iter_inner_content(), 1):
        if hasattr(block, "rows"):
            yield from _table(block, f"{prefix}/t{i}", word=True)
        else:
            yield f"{prefix}/p{i}", block


def _shapes(shapes: Any, prefix: str) -> Iterator[tuple[str, Any]]:
    for shape in shapes:
        key = f"{prefix}/shape{shape.shape_id}"
        if shape.has_text_frame:
            for i, paragraph in enumerate(shape.text_frame.paragraphs, 1):
                yield f"{key}/p{i}", paragraph
        elif shape.has_table:
            yield from _table(shape.table, key, word=False)
        elif hasattr(shape, "shapes"):
            yield from _shapes(shape.shapes, key)


def _paragraphs(document: Any) -> Iterator[tuple[str, Any]]:
    if hasattr(document, "slides"):
        for i, slide in enumerate(document.slides, 1):
            yield from _shapes(slide.shapes, f"slide{i}")
    else:
        yield from _word(document, "body")


def _plain(paragraph: Any) -> bool:
    # Both libraries expose the paragraph XML as _p. Assigning run.text can
    # silently drop drawings, field codes and breaks. Only touch plain runs.
    for child in paragraph._p:
        tag = str(child.tag).split("}")[-1]
        if tag in {"pPr", "endParaRPr"}:
            continue
        if tag != "r" or any(
            str(part.tag).split("}")[-1] not in {"rPr", "t"} for part in child
        ):
            return False
    return bool(paragraph.runs)


def inspect(path: Path, start: int = 0, limit: int = 100) -> dict[str, Any]:
    """Page through nonempty body, shape and table paragraphs in document order."""
    if start < 0 or not 1 <= limit <= 200:
        raise ValueError("Use start >= 0 and limit between 1 and 200")
    document = _open(path.suffix.lower()[1:], path)
    entries = (
        {"id": key, "text": p.text, "editable": _plain(p)}
        for key, p in _paragraphs(document)
        if p.text
    )
    page = list(islice(entries, start, start + limit + 1))
    return {
        "paragraphs": page[:limit],
        "next_start": start + limit if len(page) > limit else None,
    }


def _replace(paragraph: Any, expected: str, replacement: str) -> None:
    if not expected or paragraph.text != expected:
        raise ValueError("Paragraph text changed. Inspect the source again.")
    if not _plain(paragraph) or any(c in replacement for c in "\r\n\v\t"):
        raise ValueError("Only plain, single-line paragraph changes are supported")
    # Trim shared text at both ends so edits inside a styled run retain the
    # other runs. Choosing a style across a run boundary would be ambiguous.
    left = 0
    right = len(expected)
    end = len(replacement)
    while left < min(right, end) and expected[left] == replacement[left]:
        left += 1
    while right > left and end > left and expected[right - 1] == replacement[end - 1]:
        right -= 1
        end -= 1
    offset = 0
    for run in paragraph.runs:
        if offset <= left and right <= offset + len(run.text):
            run.text = (
                run.text[: left - offset]
                + replacement[left:end]
                + run.text[right - offset :]
            )
            return
        offset += len(run.text)
    raise ValueError("The change crosses text runs. Make a smaller edit in one run.")


def edit(path: Path, edits: list[dict[str, str]]) -> bytes:
    """Apply exact paragraph changes to an in-memory copy."""
    if not edits:
        raise ValueError("Provide at least one paragraph change")
    document = _open(path.suffix.lower()[1:], path)
    paragraphs = dict(_paragraphs(document))
    for change in edits:
        key = change["id"]
        paragraph = paragraphs.pop(key, None)
        if paragraph is None:
            raise ValueError(f"Unknown or repeated paragraph ID {key!r}")
        _replace(paragraph, change["expected"], change["replacement"])
    return _save(document)


def _size(path: Path, width: int, height: int) -> tuple[int, int]:
    with import_module("PIL.Image").open(path, formats=["PNG"]) as figure:
        w, h = figure.size
        figure.verify()
    scale = min(width / w, height / h)
    return round(w * scale), round(h * scale)


def _paper(document: Any, title: str, sections: list[_Section]) -> None:
    document.add_heading(title, level=0)
    page = document.sections[0]
    width = page.page_width - page.left_margin - page.right_margin
    height = page.page_height - page.top_margin - page.bottom_margin
    for heading, body, image in sections:
        document.add_heading(heading, level=1)
        for line in body.splitlines():
            document.add_paragraph(line)
        if image is not None:
            w, h = _size(image, width, height)
            document.add_picture(str(image), width=w, height=h)


def _deck(deck: Any, title: str, sections: list[_Section]) -> None:
    rgb = import_module("pptx.dml.color").RGBColor
    fit = import_module("pptx.enum.text").MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    width, height = 12_192_000, 6_858_000  # 16:9
    deck.slide_width, deck.slide_height = width, height
    margin = _EMU * 2 // 3
    content = width - 2 * margin

    def text(shape: Any, value: str, points: int, bold: bool) -> None:
        frame = shape.text_frame
        frame.word_wrap = True
        frame.auto_size = fit
        frame.text = value
        for paragraph in frame.paragraphs:
            paragraph.font.size = points * 12700
            paragraph.font.bold = bold
            paragraph.font.color.rgb = rgb.from_string("153749" if bold else "23313C")

    for i, (heading, body, image) in enumerate([(title, "", None), *sections]):
        slide = deck.slides.add_slide(deck.slide_layouts[5])  # title only
        label = slide.shapes.title
        label.left, label.width = margin, content
        label.top, label.height = (
            (margin // 2, _EMU) if i else (height // 4, height // 2)
        )
        text(label, heading, 30 if i else 42, True)
        if not i:
            continue
        top = 2 * _EMU
        available = height - margin - top
        body_width = content
        if image is not None:
            body_width = content * 2 // 5 if body.strip() else 0
            slot = content - body_width - (margin // 2 if body_width else 0)
            w, h = _size(image, slot, available)
            x = width - margin - (slot + w) // 2
            slide.shapes.add_picture(str(image), x, top + (available - h) // 2, w, h)
        if body.strip():
            box = slide.shapes.add_textbox(margin, top, body_width, available)
            text(box, body, 20, False)


def create(format: str, title: str, sections: list[_Section]) -> bytes:
    """Create an editable draft with one heading or slide per section."""
    if not title.strip() or not sections or any(not h.strip() for h, _, _ in sections):
        raise ValueError("Provide a title and at least one section with a heading")
    document = _open(format)
    document.core_properties.title = title
    document.core_properties.author = ""
    if format == "docx":
        _paper(document, title, sections)
    else:
        _deck(document, title, sections)
    return _save(document)
