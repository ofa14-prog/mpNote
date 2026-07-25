"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { getVersions } from "@/lib/api-client";
import type { NoteSummary } from "@/lib/types";

function formatDate(iso: string): string {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString();
}

export function NoteVersions({ noteId }: { noteId: string }) {
  const [versions, setVersions] = useState<NoteSummary[]>([]);

  useEffect(() => {
    let active = true;
    getVersions(noteId)
      .then((v) => active && setVersions(v))
      .catch(() => active && setVersions([]));
    return () => {
      active = false;
    };
  }, [noteId]);

  if (versions.length < 2) return null;

  return (
    <section aria-label="Versions" className="text-sm">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-faint">Versions</p>
      <ul className="space-y-1.5">
        {versions.map((v, i) => {
          const current = v.id === noteId;
          return (
            <li key={v.id}>
              <Link
                href={`/notes/${v.id}`}
                aria-current={current ? "page" : undefined}
                className={
                  current
                    ? "block rounded-[12px] bg-surface-raised px-3 py-2 font-medium text-fg"
                    : "block rounded-[12px] px-3 py-2 text-muted transition-colors hover:bg-surface-raised hover:text-fg"
                }
              >
                <span className="flex items-center justify-between gap-2">
                  <span>
                    {i === 0 ? "Latest" : `Version ${versions.length - i}`}
                    {current ? " · current" : ""}
                  </span>
                  <span className="text-xs text-faint">{formatDate(v.created_at)}</span>
                </span>
              </Link>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
