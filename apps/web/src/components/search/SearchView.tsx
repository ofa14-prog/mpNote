"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { SearchBar } from "@/components/ui/SearchBar";
import { searchNotes } from "@/lib/api-client";
import type { SearchHit } from "@/lib/types";

type Status = "idle" | "loading" | "done" | "error";

export function SearchView({ initialQuery = "" }: { initialQuery?: string }) {
  const [query, setQuery] = useState(initialQuery);
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);
  const abort = useRef<AbortController | null>(null);

  const run = useCallback((q: string) => {
    abort.current?.abort();
    const trimmed = q.trim();
    if (!trimmed) {
      setHits([]);
      setStatus("idle");
      return;
    }
    const controller = new AbortController();
    abort.current = controller;
    setStatus("loading");
    setError(null);
    searchNotes(trimmed, controller.signal)
      .then((results) => {
        setHits(results);
        setStatus("done");
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted) return;
        setError(e instanceof Error ? e.message : "Search failed.");
        setStatus("error");
      });
  }, []);

  // Debounce queries and keep the URL shareable.
  useEffect(() => {
    const handle = setTimeout(() => {
      run(query);
      const url = query.trim() ? `/search?q=${encodeURIComponent(query.trim())}` : "/search";
      window.history.replaceState(null, "", url);
    }, 250);
    return () => clearTimeout(handle);
  }, [query, run]);

  useEffect(() => () => abort.current?.abort(), []);

  return (
    <div className="space-y-6">
      <SearchBar
        autoFocus
        placeholder="Search your notes…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onClear={() => setQuery("")}
        aria-label="Search notes"
      />

      {status === "error" && <p className="text-sm text-danger">{error}</p>}

      {status === "done" && hits.length === 0 && query.trim() && (
        <p className="text-sm text-muted">
          No notes match &ldquo;{query.trim()}&rdquo;.
        </p>
      )}

      <ul className="space-y-3">
        {hits.map((hit) => (
          <li key={hit.note_id}>
            <Link href={`/notes/${hit.note_id}`} className="block">
              <Card interactive className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <p className="font-medium text-fg">{hit.title}</p>
                  <Badge tone="neutral">{hit.provider}</Badge>
                </div>
                <p className="mt-1.5 line-clamp-2 text-sm text-muted">{hit.snippet}</p>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}
