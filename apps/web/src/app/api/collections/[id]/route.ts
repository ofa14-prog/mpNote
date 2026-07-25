import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

function fail(e: unknown): NextResponse {
  const status = e instanceof WorkerError ? e.status : 500;
  const error = e instanceof Error ? e.message : "Unexpected error.";
  return NextResponse.json({ error }, { status });
}

export async function GET(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    return NextResponse.json(await worker.getCollection(id));
  } catch (e) {
    return fail(e);
  }
}

export async function DELETE(_request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  try {
    await worker.deleteCollection(id);
    return new NextResponse(null, { status: 204 });
  } catch (e) {
    return fail(e);
  }
}
