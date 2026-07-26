import { NextResponse } from "next/server";

import { worker } from "@/lib/worker";

export const dynamic = "force-dynamic";

const ALLOWED = new Set(["md", "html", "json", "pdf", "txt", "obsidian", "notion", "docx"]);

export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const format = new URL(request.url).searchParams.get("format") ?? "md";
  if (!ALLOWED.has(format)) {
    return NextResponse.json({ error: "Unsupported format." }, { status: 400 });
  }

  let upstream: Response;
  try {
    upstream = await fetch(`${worker.base}/notes/${id}/export?format=${format}`, {
      cache: "no-store",
    });
  } catch {
    return NextResponse.json({ error: "The processing service is unreachable." }, { status: 503 });
  }

  if (!upstream.ok) {
    const detail = await upstream.text().catch(() => "");
    return NextResponse.json(
      { error: detail || `Export failed (${upstream.status}).` },
      { status: upstream.status },
    );
  }

  // Pass through the binary body and the headers that make it a download.
  const headers = new Headers();
  const type = upstream.headers.get("content-type");
  const disposition = upstream.headers.get("content-disposition");
  if (type) headers.set("content-type", type);
  if (disposition) headers.set("content-disposition", disposition);
  return new NextResponse(upstream.body, { status: 200, headers });
}
