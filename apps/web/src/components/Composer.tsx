"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { Callout } from "@/components/ui/Callout";
import { Input } from "@/components/ui/Input";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { createJob, getJob } from "@/lib/api-client";
import type { Job } from "@/lib/types";

const STATUS_LABELS: Record<Job["status"], string> = {
  pending: "Queued…",
  ingesting: "Fetching video & metadata…",
  transcribing: "Reading the transcript…",
  structuring: "Structuring your notes…",
  completed: "Done!",
  needs_stt: "Speech-to-text required",
  failed: "Something went wrong",
};

const POLL_MS = 1200;

export function Composer() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const busy = job !== null && !isTerminal(job.status);

  const poll = useCallback(
    async (id: string) => {
      try {
        const next = await getJob(id);
        setJob(next);
        if (next.status === "completed" && next.note_id) {
          router.push(`/notes/${next.note_id}`);
          return;
        }
        if (!isTerminal(next.status)) {
          timer.current = setTimeout(() => poll(id), POLL_MS);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : "Lost connection to the service.");
        setJob(null);
      }
    },
    [router],
  );

  useEffect(() => () => void (timer.current && clearTimeout(timer.current)), []);

  const onSubmit = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();
      const trimmed = url.trim();
      if (!trimmed) return;
      setError(null);
      try {
        const created = await createJob(trimmed);
        setJob(created);
        poll(created.id);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Could not start processing.");
      }
    },
    [url, poll],
  );

  const reset = useCallback(() => {
    if (timer.current) clearTimeout(timer.current);
    setJob(null);
    setError(null);
  }, []);

  return (
    <div className="space-y-4">
      <form onSubmit={onSubmit} className="flex flex-col gap-3 sm:flex-row">
        <Input
          type="url"
          inputMode="url"
          placeholder="Paste a video URL (YouTube, Vimeo, and more)…"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          disabled={busy}
          aria-label="Video URL"
          invalid={Boolean(error)}
        />
        <Button type="submit" size="lg" loading={busy} disabled={!url.trim()}>
          Generate notes
        </Button>
      </form>

      {job && !error && (
        <div className="animate-fade-in space-y-2.5 rounded-card border border-border bg-surface p-4">
          <div className="flex items-center justify-between text-sm">
            <span className="text-fg">{STATUS_LABELS[job.status]}</span>
            <span className="tabular-nums text-faint">{job.progress}%</span>
          </div>
          <ProgressBar
            value={job.progress}
            tone={job.status === "failed" ? "danger" : "accent"}
            label="Processing progress"
          />
          {job.status === "needs_stt" && (
            <Callout variant="note" title="No subtitles found">
              {job.error ??
                "This video has no subtitles. Enable speech-to-text (ENABLE_STT) to transcribe the audio automatically."}
            </Callout>
          )}
          {job.status === "failed" && (
            <Callout variant="warning" title="Couldn't finish">
              {job.error ?? "Processing failed."}
            </Callout>
          )}
          {isTerminal(job.status) && job.status !== "completed" && (
            <Button variant="ghost" size="sm" onClick={reset}>
              Try another video
            </Button>
          )}
        </div>
      )}

      {error && (
        <Callout variant="warning" title="Couldn't start">
          {error}
        </Callout>
      )}
    </div>
  );
}

function isTerminal(status: Job["status"]): boolean {
  return status === "completed" || status === "needs_stt" || status === "failed";
}
