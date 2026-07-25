import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function DELETE(
  _request: Request,
  { params }: { params: Promise<{ id: string; noteId: string }> },
) {
  const { id, noteId } = await params;
  try {
    return NextResponse.json(await worker.removeNoteFromCollection(id, noteId));
  } catch (e) {
    const status = e instanceof WorkerError ? e.status : 500;
    const error = e instanceof Error ? e.message : "Unexpected error.";
    return NextResponse.json({ error }, { status });
  }
}
