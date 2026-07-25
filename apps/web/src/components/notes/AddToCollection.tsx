"use client";

import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { addNoteToCollection, createCollection, listCollections } from "@/lib/api-client";
import type { CollectionSummary } from "@/lib/types";

export function AddToCollection({ noteId }: { noteId: string }) {
  const [open, setOpen] = useState(false);
  const [collections, setCollections] = useState<CollectionSummary[]>([]);
  const [added, setAdded] = useState<Set<string>>(new Set());
  const [pending, setPending] = useState<string | null>(null);
  const [newName, setNewName] = useState("");
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    listCollections()
      .then(setCollections)
      .catch(() => setCollections([]));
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

  async function add(collectionId: string) {
    setPending(collectionId);
    try {
      await addNoteToCollection(collectionId, noteId);
      setAdded((prev) => new Set(prev).add(collectionId));
    } finally {
      setPending(null);
    }
  }

  async function createAndAdd(e: React.FormEvent) {
    e.preventDefault();
    const name = newName.trim();
    if (!name) return;
    setPending("__new__");
    try {
      const created = await createCollection(name);
      setCollections((prev) => [created, ...prev]);
      setNewName("");
      await add(created.id);
    } finally {
      setPending(null);
    }
  }

  return (
    <div className="relative" ref={ref}>
      <Button variant="secondary" size="sm" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        Add to collection
      </Button>
      {open && (
        <div className="animate-fade-in absolute right-0 z-10 mt-2 w-64 rounded-card border border-border bg-surface p-2 shadow-card">
          <div className="max-h-56 space-y-0.5 overflow-y-auto">
            {collections.length === 0 && (
              <p className="px-2 py-1.5 text-xs text-faint">No collections yet.</p>
            )}
            {collections.map((c) => {
              const isAdded = added.has(c.id);
              return (
                <button
                  key={c.id}
                  onClick={() => !isAdded && add(c.id)}
                  disabled={isAdded || pending === c.id}
                  className="flex w-full items-center justify-between rounded-[12px] px-2.5 py-2 text-sm text-fg transition-colors hover:bg-surface-raised disabled:opacity-60"
                >
                  <span className="truncate">{c.name}</span>
                  <span className="text-xs text-faint">{isAdded ? "Added ✓" : "Add"}</span>
                </button>
              );
            })}
          </div>
          <form onSubmit={createAndAdd} className="mt-2 flex gap-2 border-t border-border pt-2">
            <Input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="New collection…"
              className="h-9 text-sm"
              aria-label="New collection name"
            />
            <Button type="submit" size="sm" loading={pending === "__new__"} disabled={!newName.trim()}>
              Add
            </Button>
          </form>
        </div>
      )}
    </div>
  );
}
