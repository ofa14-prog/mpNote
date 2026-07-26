import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function POST(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  let language: unknown;
  try {
    ({ language } = await request.json());
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }
  if (typeof language !== "string" || language.trim().length < 2) {
    return NextResponse.json({ error: "A target language is required." }, { status: 400 });
  }
  try {
    const note = await worker.request(`/notes/${id}/translate`, {
      method: "POST",
      body: JSON.stringify({ language: language.trim() }),
    });
    return NextResponse.json(note);
  } catch (e) {
    const status = e instanceof WorkerError ? e.status : 500;
    const error = e instanceof Error ? e.message : "Unexpected error.";
    return NextResponse.json({ error }, { status });
  }
}
