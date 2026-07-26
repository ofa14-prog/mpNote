"""Note export serializers: Markdown, HTML, JSON and PDF."""

from __future__ import annotations

import html
import json
from collections.abc import Callable

from mynote.domain import (
    CalloutBlock,
    CodeBlock,
    HeadingBlock,
    ImageBlock,
    ListBlock,
    Note,
    ParagraphBlock,
    TableBlock,
)
from mynote.infrastructure.persistence.serialization import note_to_dict

_DOCX_MEDIA = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

EXPORT_MEDIA_TYPES = {
    "md": "text/markdown; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "json": "application/json",
    "pdf": "application/pdf",
    "txt": "text/plain; charset=utf-8",
    "obsidian": "text/markdown; charset=utf-8",
    "notion": "text/markdown; charset=utf-8",
    "docx": _DOCX_MEDIA,
}

# File extension per export format (some formats share the .md extension).
EXPORT_EXTENSIONS = {
    "md": "md",
    "html": "html",
    "json": "json",
    "pdf": "pdf",
    "txt": "txt",
    "obsidian": "md",
    "notion": "md",
    "docx": "docx",
}

_CALLOUT_LABEL = {"note": "Note", "warning": "Warning", "definition": "Definition"}
# Obsidian admonition types keyed by our callout variants.
_OBSIDIAN_CALLOUT = {"note": "note", "warning": "warning", "definition": "info"}


# --- Markdown -------------------------------------------------------------


def to_markdown(note: Note) -> str:
    lines: list[str] = [f"# {note.title}", ""]
    if note.source.author:
        lines.append(
            f"> Source: [{note.source.title}]({note.source.source_url}) — {note.source.author}"
        )
        lines.append("")

    for block in note.blocks:
        lines.extend(_block_to_markdown(block))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _block_to_markdown(block: object) -> list[str]:
    if isinstance(block, HeadingBlock):
        return [f"{'#' * (block.level + 1)} {block.text}"]
    if isinstance(block, ParagraphBlock):
        return [block.text]
    if isinstance(block, ListBlock):
        marker = (lambda i: f"{i + 1}.") if block.ordered else (lambda i: "-")
        return [f"{marker(i)} {item}" for i, item in enumerate(block.items)]
    if isinstance(block, TableBlock):
        header = "| " + " | ".join(block.headers) + " |"
        sep = "| " + " | ".join("---" for _ in block.headers) + " |"
        rows = ["| " + " | ".join(cell for cell in row) + " |" for row in block.rows]
        return [header, sep, *rows]
    if isinstance(block, CodeBlock):
        lang = block.language or ""
        return [f"```{lang}", block.code, "```"]
    if isinstance(block, CalloutBlock):
        label = block.title or _CALLOUT_LABEL[block.variant.value]
        return [f"> **{label}**", f"> {block.text}"]
    if isinstance(block, ImageBlock):
        return [f"![{block.caption or ''}]({block.url})"]
    return []


# --- HTML -----------------------------------------------------------------


def to_html(note: Note) -> str:
    body = "\n".join(_block_to_html(b) for b in note.blocks)
    title = html.escape(note.title)
    return _HTML_TEMPLATE.format(title=title, body=body, style=_HTML_STYLE)


def _e(text: str) -> str:
    return html.escape(text)


def _block_to_html(block: object) -> str:
    if isinstance(block, HeadingBlock):
        return f"<h{block.level + 1}>{_e(block.text)}</h{block.level + 1}>"
    if isinstance(block, ParagraphBlock):
        return f"<p>{_e(block.text)}</p>"
    if isinstance(block, ListBlock):
        tag = "ol" if block.ordered else "ul"
        items = "".join(f"<li>{_e(i)}</li>" for i in block.items)
        return f"<{tag}>{items}</{tag}>"
    if isinstance(block, TableBlock):
        head = "".join(f"<th>{_e(h)}</th>" for h in block.headers)
        rows = "".join(
            "<tr>" + "".join(f"<td>{_e(c)}</td>" for c in row) + "</tr>" for row in block.rows
        )
        return f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
    if isinstance(block, CodeBlock):
        return f"<pre><code>{_e(block.code)}</code></pre>"
    if isinstance(block, CalloutBlock):
        label = _e(block.title or _CALLOUT_LABEL[block.variant.value])
        return (
            f'<aside class="callout callout-{block.variant.value}">'
            f"<strong>{label}</strong><p>{_e(block.text)}</p></aside>"
        )
    if isinstance(block, ImageBlock):
        cap = f"<figcaption>{_e(block.caption)}</figcaption>" if block.caption else ""
        return f'<figure><img src="{_e(block.url)}" alt="{_e(block.caption or "")}"/>{cap}</figure>'
    return ""


# --- JSON -----------------------------------------------------------------


def to_json(note: Note) -> str:
    return json.dumps(note_to_dict(note), ensure_ascii=False, indent=2)


# --- PDF ------------------------------------------------------------------


def to_pdf(note: Note) -> bytes:
    try:
        from weasyprint import HTML  # imported lazily; optional dependency
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise RuntimeError(
            "PDF export requires the 'pdf' extra (weasyprint). Install with: pip install '.[pdf]'"
        ) from exc
    return HTML(string=to_html(note)).write_pdf()


# --- Plain text -----------------------------------------------------------


def to_txt(note: Note) -> str:
    lines: list[str] = [note.title, "=" * len(note.title), ""]
    for block in note.blocks:
        if isinstance(block, HeadingBlock):
            lines += [block.text, "-" * len(block.text)]
        elif isinstance(block, ParagraphBlock):
            lines.append(block.text)
        elif isinstance(block, ListBlock):
            for i, item in enumerate(block.items):
                lines.append(f"{i + 1}. {item}" if block.ordered else f"  - {item}")
        elif isinstance(block, TableBlock):
            lines.append("\t".join(block.headers))
            lines += ["\t".join(row) for row in block.rows]
        elif isinstance(block, CodeBlock):
            lines += ["    " + line for line in block.code.splitlines()]
        elif isinstance(block, CalloutBlock):
            label = block.title or _CALLOUT_LABEL[block.variant.value]
            lines.append(f"[{label.upper()}] {block.text}")
        elif isinstance(block, ImageBlock):
            lines.append(f"[image: {block.caption or block.url[:40]}]")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# --- Obsidian / Notion Markdown ------------------------------------------


def _markdown_with_callout(note: Note, callout: Callable[[CalloutBlock], list[str]]) -> str:
    lines: list[str] = [f"# {note.title}", ""]
    for block in note.blocks:
        rendered = callout(block) if isinstance(block, CalloutBlock) else _block_to_markdown(block)
        lines.extend(rendered)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def to_obsidian(note: Note) -> str:
    def callout(block: CalloutBlock) -> list[str]:
        kind = _OBSIDIAN_CALLOUT[block.variant.value]
        title = block.title or _CALLOUT_LABEL[block.variant.value]
        return [f"> [!{kind}] {title}", f"> {block.text}"]

    return _markdown_with_callout(note, callout)


def to_notion(note: Note) -> str:
    # Notion imports standard Markdown; render callouts as emoji blockquotes.
    emoji = {"note": "📝", "warning": "⚠️", "definition": "📘"}

    def callout(block: CalloutBlock) -> list[str]:
        title = block.title or _CALLOUT_LABEL[block.variant.value]
        return [f"> {emoji[block.variant.value]} **{title}**", ">", f"> {block.text}"]

    return _markdown_with_callout(note, callout)


# --- DOCX -----------------------------------------------------------------


def to_docx(note: Note) -> bytes:
    import base64
    from io import BytesIO

    from docx import Document
    from docx.shared import Pt

    document = Document()
    document.add_heading(note.title, level=0)

    for block in note.blocks:
        if isinstance(block, HeadingBlock):
            document.add_heading(block.text, level=min(block.level, 4))
        elif isinstance(block, ParagraphBlock):
            document.add_paragraph(block.text)
        elif isinstance(block, ListBlock):
            style = "List Number" if block.ordered else "List Bullet"
            for item in block.items:
                document.add_paragraph(item, style=style)
        elif isinstance(block, TableBlock):
            table = document.add_table(rows=1, cols=len(block.headers))
            table.style = "Light Grid Accent 1"
            for cell, header in zip(table.rows[0].cells, block.headers, strict=False):
                cell.text = header
            for row in block.rows:
                cells = table.add_row().cells
                for cell, value in zip(cells, row, strict=False):
                    cell.text = value
        elif isinstance(block, CodeBlock):
            para = document.add_paragraph()
            run = para.add_run(block.code)
            run.font.name = "Courier New"
            run.font.size = Pt(9)
        elif isinstance(block, CalloutBlock):
            label = block.title or _CALLOUT_LABEL[block.variant.value]
            para = document.add_paragraph()
            para.add_run(f"{label}: ").bold = True
            para.add_run(block.text)
        elif isinstance(block, ImageBlock):
            if block.url.startswith("data:image"):
                try:
                    payload = block.url.split(",", 1)[1]
                    document.add_picture(BytesIO(base64.b64decode(payload)))
                except Exception:  # noqa: BLE001 — skip an undecodable image
                    pass
            if block.caption:
                caption = document.add_paragraph()
                caption.add_run(block.caption).italic = True

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# --- Dispatch -------------------------------------------------------------

_TEXT_EXPORTERS: dict[str, Callable[[Note], str]] = {
    "md": to_markdown,
    "html": to_html,
    "json": to_json,
    "txt": to_txt,
    "obsidian": to_obsidian,
    "notion": to_notion,
}


def export_note(note: Note, fmt: str) -> bytes:
    if fmt in _TEXT_EXPORTERS:
        return _TEXT_EXPORTERS[fmt](note).encode("utf-8")
    if fmt == "pdf":
        return to_pdf(note)
    if fmt == "docx":
        return to_docx(note)
    raise ValueError(f"Unsupported export format: {fmt}")


_HTML_STYLE = """
:root { color-scheme: light dark; }
body { max-width: 46rem; margin: 3rem auto; padding: 0 1.25rem;
  font: 16px/1.7 -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  color: #1c1c1e; }
h1,h2,h3,h4 { line-height: 1.25; margin: 2rem 0 .6rem; }
h1 { font-size: 1.9rem; } h2 { font-size: 1.45rem; } h3 { font-size: 1.2rem; }
p { margin: .6rem 0; } ul,ol { margin: .6rem 0 .6rem 1.4rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th,td { border: 1px solid #d8d8dc; padding: .5rem .7rem; text-align: left; }
th { background: #f5f5f7; }
pre { background: #f5f5f7; padding: 1rem; border-radius: 12px; overflow: auto; }
code { font-family: 'SF Mono', ui-monospace, Menlo, monospace; font-size: .9em; }
.callout { border-radius: 14px; padding: .9rem 1.1rem; margin: 1rem 0;
  border: 1px solid #e2e2e6; background: #f7f7f9; }
.callout p { margin: .3rem 0 0; }
.callout-warning { background: #fff6ed; border-color: #f2c48d; }
.callout-definition { background: #eef4ff; border-color: #b9cdf5; }
figure { margin: 1.25rem 0; } img { max-width: 100%; border-radius: 12px; }
figcaption { color: #6b6b70; font-size: .85rem; margin-top: .4rem; }
""".strip()

_HTML_TEMPLATE = (
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8"/>\n'
    '<meta name="viewport" content="width=device-width, initial-scale=1"/>\n'
    "<title>{title}</title>\n<style>{style}</style>\n</head>\n<body>\n"
    "<h1>{title}</h1>\n{body}\n</body>\n</html>\n"
)
