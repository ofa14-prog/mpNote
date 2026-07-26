"use client";

import { useCallback, useEffect, useState } from "react";

import { Card } from "@/components/ui/Card";
import { cn } from "@/lib/cn";
import { getFlashcards, getQuiz } from "@/lib/api-client";
import type { FlashCard, QuizQuestion } from "@/lib/types";

type Tab = "flashcards" | "quiz";
type Status = "idle" | "loading" | "done" | "error";

export function StudyView({ noteId }: { noteId: string }) {
  const [tab, setTab] = useState<Tab>("flashcards");

  return (
    <div className="space-y-6">
      <div
        role="tablist"
        aria-label="Study mode"
        className="inline-flex gap-1 rounded-pill border border-border bg-surface p-1"
      >
        {(["flashcards", "quiz"] as const).map((t) => (
          <button
            key={t}
            role="tab"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={cn(
              "rounded-pill px-4 py-1.5 text-sm font-medium transition-colors",
              tab === t ? "bg-accent text-accent-fg" : "text-muted hover:text-fg",
            )}
          >
            {t === "flashcards" ? "Flashcards" : "Quiz"}
          </button>
        ))}
      </div>

      {tab === "flashcards" ? <Flashcards noteId={noteId} /> : <Quiz noteId={noteId} />}
    </div>
  );
}

function useStudyData<T>(loader: () => Promise<T[]>) {
  const [data, setData] = useState<T[]>([]);
  const [status, setStatus] = useState<Status>("idle");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setStatus("loading");
    setError(null);
    loader()
      .then((d) => {
        setData(d);
        setStatus("done");
      })
      .catch((e: unknown) => {
        setError(e instanceof Error ? e.message : "Could not generate. Is an LLM key configured?");
        setStatus("error");
      });
  }, [loader]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, status, error, reload: load };
}

function StatusLine({ status, error }: { status: Status; error: string | null }) {
  if (status === "loading") return <p className="text-sm text-muted">Generating…</p>;
  if (status === "error") return <p className="text-sm text-danger">{error}</p>;
  return null;
}

function Flashcards({ noteId }: { noteId: string }) {
  const loader = useCallback(() => getFlashcards(noteId), [noteId]);
  const { data, status, error } = useStudyData<FlashCard>(loader);
  const [flipped, setFlipped] = useState<Set<number>>(new Set());

  const toggle = (i: number) =>
    setFlipped((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i);
      else next.add(i);
      return next;
    });

  return (
    <div className="space-y-4">
      <StatusLine status={status} error={error} />
      {status === "done" && data.length === 0 && (
        <p className="text-sm text-muted">No flashcards were generated.</p>
      )}
      <div className="grid gap-3 sm:grid-cols-2">
        {data.map((card, i) => {
          const isFlipped = flipped.has(i);
          return (
            <button key={i} onClick={() => toggle(i)} className="text-left">
              <Card interactive className="flex min-h-[7rem] flex-col justify-between p-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-faint">
                  {isFlipped ? "Answer" : "Question"}
                </p>
                <p className="mt-2 text-fg">{isFlipped ? card.back : card.front}</p>
              </Card>
            </button>
          );
        })}
      </div>
    </div>
  );
}

function Quiz({ noteId }: { noteId: string }) {
  const loader = useCallback(() => getQuiz(noteId), [noteId]);
  const { data, status, error } = useStudyData<QuizQuestion>(loader);
  const [answers, setAnswers] = useState<Record<number, number>>({});

  return (
    <div className="space-y-5">
      <StatusLine status={status} error={error} />
      {status === "done" && data.length === 0 && (
        <p className="text-sm text-muted">No quiz questions were generated.</p>
      )}
      <ol className="space-y-5">
        {data.map((q, qi) => {
          const chosen = answers[qi];
          const answered = chosen !== undefined;
          return (
            <li key={qi}>
              <Card className="space-y-3 p-4">
                <p className="font-medium text-fg">
                  {qi + 1}. {q.question}
                </p>
                <div className="grid gap-2">
                  {q.options.map((opt, oi) => {
                    const isCorrect = oi === q.answer_index;
                    const isChosen = chosen === oi;
                    const show = answered && (isChosen || isCorrect);
                    return (
                      <button
                        key={oi}
                        disabled={answered}
                        onClick={() => setAnswers((prev) => ({ ...prev, [qi]: oi }))}
                        className={cn(
                          "rounded-[14px] border px-3 py-2 text-left text-sm transition-colors",
                          !answered && "border-border hover:bg-surface-raised",
                          show && isCorrect && "border-success/50 bg-success/10 text-fg",
                          answered && isChosen && !isCorrect && "border-danger/50 bg-danger/10",
                          answered && !show && "border-border opacity-60",
                        )}
                      >
                        {opt}
                        {show && isCorrect && <span className="ml-2 text-success">✓</span>}
                      </button>
                    );
                  })}
                </div>
                {answered && q.explanation && (
                  <p className="text-sm text-muted">{q.explanation}</p>
                )}
              </Card>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
