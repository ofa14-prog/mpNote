import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function POST(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let noteId: unknown;
  try {
    ({ note_id: noteId } = await request.json());
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }
  if (typeof noteId !== "string" || !noteId) {
    return NextResponse.json({ error: "note_id is required." }, { status: 400 });
  }
  try {
    return NextResponse.json(await worker.addNoteToCollection(id, noteId));
  } catch (e) {
    const status = e instanceof WorkerError ? e.status : 500;
    const error = e instanceof Error ? e.message : "Unexpected error.";
    return NextResponse.json({ error }, { status });
  }
}
