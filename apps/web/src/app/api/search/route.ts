import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const q = (params.get("q") ?? "").trim();
  if (!q) {
    return NextResponse.json([]);
  }
  const limit = Number(params.get("limit") ?? 10);
  try {
    const hits = await worker.search(q, Number.isFinite(limit) ? limit : 10);
    return NextResponse.json(hits);
  } catch (e) {
    const status = e instanceof WorkerError ? e.status : 500;
    const error = e instanceof Error ? e.message : "Unexpected error.";
    return NextResponse.json({ error }, { status });
  }
}
