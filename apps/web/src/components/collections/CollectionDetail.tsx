"use client";

import Link from "next/link";
import { useState } from "react";

import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { removeNoteFromCollection } from "@/lib/api-client";
import type { Collection } from "@/lib/types";

export function CollectionDetail({ collection }: { collection: Collection }) {
  const [notes, setNotes] = useState(collection.notes);
  const [pending, setPending] = useState<string | null>(null);

  async function remove(noteId: string) {
    setPending(noteId);
    try {
      const updated = await removeNoteFromCollection(collection.id, noteId);
      setNotes(updated.notes);
    } finally {
      setPending(null);
    }
  }

  if (notes.length === 0) {
    return (
      <p className="text-sm text-muted">
        This collection is empty. Open a note and use &ldquo;Add to collection&rdquo; to add it here.
      </p>
    );
  }

  return (
    <ul className="space-y-3">
      {notes.map((note) => (
        <li key={note.id}>
          <Card className="flex items-center justify-between gap-3 p-4">
            <Link href={`/notes/${note.id}`} className="min-w-0 flex-1">
              <p className="truncate font-medium text-fg hover:underline">{note.title}</p>
              <p className="mt-1 text-xs text-faint">{note.provider}</p>
            </Link>
            <Button
              variant="ghost"
              size="sm"
              loading={pending === note.id}
              onClick={() => remove(note.id)}
            >
              Remove
            </Button>
          </Card>
        </li>
      ))}
    </ul>
  );
}
