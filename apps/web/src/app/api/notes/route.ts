import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function POST(request: Request) {
  let url: unknown;
  try {
    ({ url } = await request.json());
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }
  if (typeof url !== "string" || url.trim().length < 4) {
    return NextResponse.json({ error: "Please provide a valid video URL." }, { status: 400 });
  }

  try {
    const job = await worker.createJob(url.trim());
    return NextResponse.json(job, { status: 202 });
  } catch (e) {
    return errorResponse(e);
  }
}

export async function GET() {
  try {
    const notes = await worker.listNotes(20);
    return NextResponse.json(notes);
  } catch (e) {
    return errorResponse(e);
  }
}

function errorResponse(e: unknown): NextResponse {
  const status = e instanceof WorkerError ? e.status : 500;
  const error = e instanceof Error ? e.message : "Unexpected error.";
  return NextResponse.json({ error }, { status });
}
