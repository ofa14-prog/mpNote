import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";

import { StudyView } from "@/components/study/StudyView";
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
  return { title: note ? `Study · ${note.title}` : "Study" };
}

export default async function StudyPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const note = await loadNote(id);
  if (!note) notFound();

  return (
    <div className="space-y-8">
      <Link
        href={`/notes/${id}`}
        className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg"
      >
        <span aria-hidden="true">←</span> Back to note
      </Link>
      <div className="space-y-1">
        <p className="text-sm text-faint">Study</p>
        <h1 className="text-2xl font-semibold tracking-tight">{note.title}</h1>
      </div>
      <StudyView noteId={id} />
    </div>
  );
}
