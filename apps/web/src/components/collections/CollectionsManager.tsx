"use client";

import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { createCollection } from "@/lib/api-client";
import type { CollectionSummary } from "@/lib/types";

export function CollectionsManager({ initial }: { initial: CollectionSummary[] }) {
  const [collections, setCollections] = useState(initial);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onCreate(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    setBusy(true);
    setError(null);
    try {
      const created = await createCollection(trimmed);
      setCollections((prev) => [created, ...prev]);
      setName("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create collection.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={onCreate} className="flex flex-col gap-3 sm:flex-row">
        <Input
          placeholder="New collection name…"
          value={name}
          onChange={(e) => setName(e.target.value)}
          aria-label="Collection name"
        />
        <Button type="submit" loading={busy} disabled={!name.trim()}>
          Create
        </Button>
      </form>
      {error && <p className="text-sm text-danger">{error}</p>}

      {collections.length === 0 ? (
        <p className="text-sm text-muted">No collections yet. Create one to group your notes.</p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {collections.map((c) => (
            <li key={c.id}>
              <Link href={`/collections/${c.id}`} className="block">
                <Card interactive className="flex items-center justify-between p-4">
                  <span className="font-medium text-fg">{c.name}</span>
                  <span className="text-xs text-faint">
                    {c.note_count} {c.note_count === 1 ? "note" : "notes"}
                  </span>
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
