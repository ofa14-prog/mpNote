import { slugify } from "@/lib/slug";
import type { Block } from "@/lib/types";

/** Builds a table of contents from heading blocks (levels 1–3). */
export function TableOfContents({ blocks }: { blocks: Block[] }) {
  const headings = blocks
    .filter((b): b is Extract<Block, { type: "heading" }> => b.type === "heading")
    .filter((h) => h.level <= 3);

  if (headings.length < 2) return null;

  return (
    <nav aria-label="Table of contents" className="text-sm">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-faint">On this page</p>
      <ul className="space-y-1.5 border-l border-border">
        {headings.map((h, i) => (
          <li key={i} style={{ paddingLeft: `${(Math.min(h.level, 3) - 1) * 12 + 12}px` }}>
            <a
              href={`#${slugify(h.text)}`}
              className="-ml-px block border-l-2 border-transparent pl-3 text-muted transition-colors hover:border-accent hover:text-fg"
            >
              {h.text}
            </a>
          </li>
        ))}
      </ul>
    </nav>
  );
}
