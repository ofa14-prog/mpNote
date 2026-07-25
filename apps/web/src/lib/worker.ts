import "server-only";

/**
 * Server-side gateway to the worker. The browser never calls the worker
 * directly — BFF route handlers and server components go through here, keeping
 * the worker URL and any future auth on the server.
 */
const WORKER_URL = process.env.WORKER_URL ?? "http://localhost:8000";

export class WorkerError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "WorkerError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${WORKER_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
      cache: "no-store",
    });
  } catch (cause) {
    throw new WorkerError("The processing service is unreachable.", 503);
  }

  if (!res.ok) {
    const detail = await safeDetail(res);
    throw new WorkerError(detail, res.status);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

async function safeDetail(res: Response): Promise<string> {
  try {
    const body = await res.json();
    return typeof body?.detail === "string" ? body.detail : `Request failed (${res.status}).`;
  } catch {
    return `Request failed (${res.status}).`;
  }
}

export const worker = {
  base: WORKER_URL,
  createJob: (url: string) => request("/jobs", { method: "POST", body: JSON.stringify({ url }) }),
  getJob: (id: string) => request(`/jobs/${id}`),
  getNote: (id: string) => request(`/notes/${id}`),
  listNotes: (limit = 20) => request(`/notes?limit=${limit}`),
  search: (q: string, limit = 10) =>
    request(`/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  listCollections: () => request(`/collections`),
  getCollection: (id: string) => request(`/collections/${id}`),
  createCollection: (name: string) =>
    request(`/collections`, { method: "POST", body: JSON.stringify({ name }) }),
  deleteCollection: (id: string) => request(`/collections/${id}`, { method: "DELETE" }),
  addNoteToCollection: (id: string, noteId: string) =>
    request(`/collections/${id}/notes`, {
      method: "POST",
      body: JSON.stringify({ note_id: noteId }),
    }),
  removeNoteFromCollection: (id: string, noteId: string) =>
    request(`/collections/${id}/notes/${noteId}`, { method: "DELETE" }),
  getVersions: (noteId: string) => request(`/notes/${noteId}/versions`),
  request,
};
