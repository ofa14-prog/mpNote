import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    return NextResponse.json(await worker.request(`/notes/${id}/flashcards`));
  } catch (e) {
    const status = e instanceof WorkerError ? e.status : 500;
    const error = e instanceof Error ? e.message : "Unexpected error.";
    return NextResponse.json({ error }, { status });
  }
}
