"use client";

import type { Job, Note, SearchHit } from "@/lib/types";

/** Browser-side client that talks to the Next.js BFF (`/api/*`). */

async function json<T>(res: Response): Promise<T> {
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(body?.error ?? `Request failed (${res.status}).`);
  }
  return body as T;
}

export async function createJob(url: string): Promise<Job> {
  const res = await fetch("/api/notes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return json<Job>(res);
}

export async function getJob(id: string): Promise<Job> {
  return json<Job>(await fetch(`/api/jobs/${id}`, { cache: "no-store" }));
}

export async function getNote(id: string): Promise<Note> {
  return json<Note>(await fetch(`/api/notes/${id}`, { cache: "no-store" }));
}

export function exportUrl(noteId: string, format: "md" | "html" | "json" | "pdf"): string {
  return `/api/notes/${noteId}/export?format=${format}`;
}

export async function searchNotes(query: string, signal?: AbortSignal): Promise<SearchHit[]> {
  const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
    cache: "no-store",
    signal,
  });
  return json<SearchHit[]>(res);
}
