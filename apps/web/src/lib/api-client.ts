"use client";

import type {
  Collection,
  CollectionSummary,
  FlashCard,
  Job,
  Note,
  NoteSummary,
  QuizQuestion,
  SearchHit,
} from "@/lib/types";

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

export type ExportFormat =
  | "md"
  | "html"
  | "pdf"
  | "docx"
  | "txt"
  | "obsidian"
  | "notion"
  | "json";

export function exportUrl(noteId: string, format: ExportFormat): string {
  return `/api/notes/${noteId}/export?format=${format}`;
}

export async function searchNotes(query: string, signal?: AbortSignal): Promise<SearchHit[]> {
  const res = await fetch(`/api/search?q=${encodeURIComponent(query)}`, {
    cache: "no-store",
    signal,
  });
  return json<SearchHit[]>(res);
}

export async function listCollections(): Promise<CollectionSummary[]> {
  return json<CollectionSummary[]>(await fetch("/api/collections", { cache: "no-store" }));
}

export async function createCollection(name: string): Promise<CollectionSummary> {
  const res = await fetch("/api/collections", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  return json<CollectionSummary>(res);
}

export async function addNoteToCollection(collectionId: string, noteId: string): Promise<Collection> {
  const res = await fetch(`/api/collections/${collectionId}/notes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ note_id: noteId }),
  });
  return json<Collection>(res);
}

export async function removeNoteFromCollection(
  collectionId: string,
  noteId: string,
): Promise<Collection> {
  const res = await fetch(`/api/collections/${collectionId}/notes/${noteId}`, {
    method: "DELETE",
  });
  return json<Collection>(res);
}

export async function getVersions(noteId: string): Promise<NoteSummary[]> {
  return json<NoteSummary[]>(
    await fetch(`/api/notes/${noteId}/versions`, { cache: "no-store" }),
  );
}

export async function getFlashcards(noteId: string): Promise<FlashCard[]> {
  return json<FlashCard[]>(await fetch(`/api/notes/${noteId}/flashcards`, { cache: "no-store" }));
}

export async function getQuiz(noteId: string): Promise<QuizQuestion[]> {
  return json<QuizQuestion[]>(await fetch(`/api/notes/${noteId}/quiz`, { cache: "no-store" }));
}

export async function getRelated(noteId: string): Promise<SearchHit[]> {
  return json<SearchHit[]>(await fetch(`/api/notes/${noteId}/related`, { cache: "no-store" }));
}

export async function translateNote(noteId: string, language: string): Promise<Note> {
  const res = await fetch(`/api/notes/${noteId}/translate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ language }),
  });
  return json<Note>(res);
}
