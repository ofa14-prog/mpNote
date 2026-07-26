import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";

import { AddToCollection } from "@/components/notes/AddToCollection";
import { ExportMenu } from "@/components/notes/ExportMenu";
import { NoteRenderer } from "@/components/notes/NoteRenderer";
import { NoteVersions } from "@/components/notes/NoteVersions";
import { RelatedNotes } from "@/components/notes/RelatedNotes";
import { TableOfContents } from "@/components/notes/TableOfContents";
import { TranslateControl } from "@/components/notes/TranslateControl";
import { Badge } from "@/components/ui/Badge";
import { WorkerError, worker } from "@/lib/worker";
import type { Note } from "@/lib/types";

async function loadNote(id: string): Promise<Note | null> {
  try {
    return (await worker.getNote(id)) as Note;
  } catch (e) {
    if (e instanceof WorkerError && e.status === 404) return null;
    throw e;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const note = await loadNote(id).catch(() => null);
  return { title: note?.title ?? "Note" };
}

export default async function NotePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const note = await loadNote(id);
  if (!note) notFound();

  return (
    <div className="space-y-8">
      <Link href="/" className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg">
        <span aria-hidden="true">←</span> Home
      </Link>

      <header className="space-y-3 border-b border-border pb-6">
        <div className="flex items-start justify-between gap-4">
          <h1 className="text-balance text-3xl font-semibold tracking-tight">{note.title}</h1>
          <div className="flex flex-shrink-0 flex-wrap items-center justify-end gap-2">
            <Link
              href={`/notes/${note.id}/study`}
              className="inline-flex h-8 items-center rounded-pill border border-border-strong bg-surface px-3.5 text-sm font-medium text-fg transition-colors hover:bg-surface-raised"
            >
              Study
            </Link>
            <TranslateControl noteId={note.id} />
            <AddToCollection noteId={note.id} />
            <ExportMenu noteId={note.id} />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
          <Badge tone="accent">{note.source.provider}</Badge>
          {note.source.author && <span>{note.source.author}</span>}
          <a
            href={note.source.source_url}
            target="_blank"
            rel="noreferrer"
            className="text-accent hover:underline"
          >
            Source video ↗
          </a>
        </div>
      </header>

      <div className="lg:grid lg:grid-cols-[1fr_15rem] lg:gap-10">
        <div className="min-w-0">
          <NoteRenderer blocks={note.blocks} />
        </div>
        <aside className="mt-10 lg:mt-0">
          <div className="space-y-8 lg:sticky lg:top-20">
            <TableOfContents blocks={note.blocks} />
            <NoteVersions noteId={note.id} />
            <RelatedNotes noteId={note.id} />
          </div>
        </aside>
      </div>
    </div>
  );
}
