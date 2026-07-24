import { createElement } from "react";

import { Callout } from "@/components/ui/Callout";
import { cn } from "@/lib/cn";
import { slugify } from "@/lib/slug";
import type { Block } from "@/lib/types";

/**
 * Renders a note's blocks as calm, textbook-grade documentation. Headings get
 * stable anchor ids so the table of contents can link to them.
 */
export function NoteRenderer({ blocks }: { blocks: Block[] }) {
  return (
    <article className="space-y-5">
      {blocks.map((block, i) => (
        <BlockView key={i} block={block} />
      ))}
    </article>
  );
}

function BlockView({ block }: { block: Block }) {
  switch (block.type) {
    case "heading": {
      const level = Math.min(4, Math.max(1, block.level));
      const tag = `h${Math.min(level + 1, 6)}`;
      const sizes: Record<number, string> = {
        1: "text-2xl font-semibold mt-10",
        2: "text-xl font-semibold mt-8",
        3: "text-lg font-semibold mt-6",
        4: "text-base font-semibold mt-5",
      };
      return createElement(
        tag,
        { id: slugify(block.text), className: cn("scroll-mt-24 text-fg", sizes[level]) },
        block.text,
      );
    }
    case "paragraph":
      return <p className="leading-[1.75] text-fg/90">{block.text}</p>;
    case "list":
      return block.ordered ? (
        <ol className="ml-5 list-decimal space-y-1.5 text-fg/90 marker:text-faint">
          {block.items.map((item, i) => (
            <li key={i} className="pl-1 leading-relaxed">
              {item}
            </li>
          ))}
        </ol>
      ) : (
        <ul className="ml-5 list-disc space-y-1.5 text-fg/90 marker:text-faint">
          {block.items.map((item, i) => (
            <li key={i} className="pl-1 leading-relaxed">
              {item}
            </li>
          ))}
        </ul>
      );
    case "table":
      return (
        <div className="overflow-x-auto rounded-card border border-border">
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr className="bg-surface-raised">
                {block.headers.map((h, i) => (
                  <th key={i} className="border-b border-border px-4 py-2.5 text-left font-semibold">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row, r) => (
                <tr key={r} className="border-b border-border last:border-0">
                  {row.map((cell, c) => (
                    <td key={c} className="px-4 py-2.5 align-top text-fg/90">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "code":
      return (
        <pre className="overflow-x-auto rounded-card border border-border bg-surface-raised p-4 text-sm">
          <code className="font-mono text-fg/90">{block.code}</code>
        </pre>
      );
    case "callout":
      return (
        <Callout variant={block.variant} title={block.title}>
          {block.text}
        </Callout>
      );
    case "image":
      return (
        <figure className="space-y-2">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={block.url}
            alt={block.caption ?? ""}
            className="w-full rounded-card border border-border"
            loading="lazy"
          />
          {block.caption && (
            <figcaption className="text-sm text-muted">{block.caption}</figcaption>
          )}
        </figure>
      );
    default:
      return null;
  }
}
