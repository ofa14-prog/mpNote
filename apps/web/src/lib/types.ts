/** Shared types mirroring the worker's JSON contract. */

export type JobStatus =
  | "pending"
  | "ingesting"
  | "transcribing"
  | "structuring"
  | "completed"
  | "needs_stt"
  | "failed";

export interface Job {
  id: string;
  url: string;
  status: JobStatus;
  progress: number;
  note_id: string | null;
  title: string | null;
  error: string | null;
}

export type CalloutVariant = "note" | "warning" | "definition";

export type Block =
  | { type: "heading"; level: number; text: string }
  | { type: "paragraph"; text: string }
  | { type: "list"; ordered: boolean; items: string[] }
  | { type: "table"; headers: string[]; rows: string[][] }
  | { type: "code"; language: string | null; code: string }
  | { type: "callout"; variant: CalloutVariant; title: string | null; text: string }
  | { type: "image"; url: string; caption: string | null; timestamp?: number | null };

export interface VideoSource {
  source_url: string;
  provider: string;
  video_id: string;
  title: string;
  author: string | null;
  duration: number | null;
  language: string | null;
  thumbnail: string | null;
}

export interface Note {
  id: string;
  title: string;
  language: string | null;
  created_at: string;
  source: VideoSource;
  blocks: Block[];
}

export interface NoteSummary {
  id: string;
  title: string;
  provider: string;
  author: string | null;
  created_at: string;
}

export interface SearchHit {
  note_id: string;
  title: string;
  provider: string;
  score: number;
  snippet: string;
}

export interface FlashCard {
  front: string;
  back: string;
}

export interface QuizQuestion {
  question: string;
  options: string[];
  answer_index: number;
  explanation: string | null;
}

export interface CollectionSummary {
  id: string;
  name: string;
  note_count: number;
  created_at: string;
}

export interface Collection {
  id: string;
  name: string;
  created_at: string;
  notes: NoteSummary[];
}
