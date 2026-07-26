"use client";

import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { exportUrl, type ExportFormat } from "@/lib/api-client";

const FORMATS: { key: ExportFormat; label: string; ext: string }[] = [
  { key: "md", label: "Markdown", ext: "md" },
  { key: "docx", label: "Word", ext: "docx" },
  { key: "pdf", label: "PDF", ext: "pdf" },
  { key: "html", label: "HTML", ext: "html" },
  { key: "obsidian", label: "Obsidian", ext: "md" },
  { key: "notion", label: "Notion", ext: "md" },
  { key: "txt", label: "Plain text", ext: "txt" },
  { key: "json", label: "JSON", ext: "json" },
];

export function ExportMenu({ noteId }: { noteId: string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <Button
        variant="secondary"
        size="sm"
        onClick={() => setOpen((v) => !v)}
        aria-haspopup="menu"
        aria-expanded={open}
      >
        Export
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
          <path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
        </svg>
      </Button>
      {open && (
        <div
          role="menu"
          className="animate-fade-in absolute right-0 z-10 mt-2 w-44 overflow-hidden rounded-card border border-border bg-surface p-1 shadow-card"
        >
          {FORMATS.map((f) => (
            <a
              key={f.key}
              role="menuitem"
              href={exportUrl(noteId, f.key)}
              className="flex items-center justify-between rounded-[14px] px-3 py-2 text-sm text-fg transition-colors hover:bg-surface-raised"
              onClick={() => setOpen(false)}
            >
              {f.label}
              <span className="text-xs text-faint">.{f.ext}</span>
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
