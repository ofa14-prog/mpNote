"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { getRelated } from "@/lib/api-client";
import type { SearchHit } from "@/lib/types";

export function RelatedNotes({ noteId }: { noteId: string }) {
  const [related, setRelated] = useState<SearchHit[]>([]);

  useEffect(() => {
    let active = true;
    getRelated(noteId)
      .then((r) => active && setRelated(r))
      .catch(() => active && setRelated([]));
    return () => {
      active = false;
    };
  }, [noteId]);

  if (related.length === 0) return null;

  return (
    <section aria-label="Related notes" className="text-sm">
      <p className="mb-3 text-xs font-semibold uppercase tracking-wide text-faint">Related</p>
      <ul className="space-y-1.5">
        {related.map((hit) => (
          <li key={hit.note_id}>
            <Link
              href={`/notes/${hit.note_id}`}
              className="block rounded-[12px] px-3 py-2 text-muted transition-colors hover:bg-surface-raised hover:text-fg"
            >
              {hit.title}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
