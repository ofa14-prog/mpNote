import { NextResponse } from "next/server";

import { WorkerError, worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

function fail(e: unknown): NextResponse {
  const status = e instanceof WorkerError ? e.status : 500;
  const error = e instanceof Error ? e.message : "Unexpected error.";
  return NextResponse.json({ error }, { status });
}

export async function GET() {
  try {
    return NextResponse.json(await worker.listCollections());
  } catch (e) {
    return fail(e);
  }
}

export async function POST(request: Request) {
  let name: unknown;
  try {
    ({ name } = await request.json());
  } catch {
    return NextResponse.json({ error: "Invalid request body." }, { status: 400 });
  }
  if (typeof name !== "string" || !name.trim()) {
    return NextResponse.json({ error: "A collection name is required." }, { status: 400 });
  }
  try {
    return NextResponse.json(await worker.createCollection(name.trim()), { status: 201 });
  } catch (e) {
    return fail(e);
  }
}
