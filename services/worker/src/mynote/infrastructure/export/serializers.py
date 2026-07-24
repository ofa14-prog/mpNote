"""Note export serializers: Markdown, HTML, JSON and PDF."""

from __future__ import annotations

import html
import json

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

EXPORT_MEDIA_TYPES = {
    "md": "text/markdown; charset=utf-8",
    "html": "text/html; charset=utf-8",
    "json": "application/json",
    "pdf": "application/pdf",
}

_CALLOUT_LABEL = {"note": "Note", "warning": "Warning", "definition": "Definition"}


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


# --- Dispatch -------------------------------------------------------------


def export_note(note: Note, fmt: str) -> bytes:
    if fmt == "md":
        return to_markdown(note).encode("utf-8")
    if fmt == "html":
        return to_html(note).encode("utf-8")
    if fmt == "json":
        return to_json(note).encode("utf-8")
    if fmt == "pdf":
        return to_pdf(note)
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
