"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/Button";
import { translateNote } from "@/lib/api-client";

const LANGUAGES = [
  "English",
  "Türkçe",
  "Español",
  "Deutsch",
  "Français",
  "Italiano",
  "Português",
  "Русский",
  "العربية",
  "हिन्दी",
  "中文",
  "日本語",
];

export function TranslateControl({ noteId }: { noteId: string }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function translate(language: string) {
    setBusy(language);
    setError(null);
    try {
      const note = await translateNote(noteId, language);
      router.push(`/notes/${note.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Translation failed.");
      setBusy(null);
    }
  }

  return (
    <div className="relative" ref={ref}>
      <Button
        variant="secondary"
        size="sm"
        onClick={() => setOpen((v) => !v)}
        loading={busy !== null}
        aria-expanded={open}
      >
        Translate
      </Button>
      {open && (
        <div className="animate-fade-in absolute right-0 z-10 mt-2 w-48 rounded-card border border-border bg-surface p-1 shadow-card">
          {error && <p className="px-2 py-1 text-xs text-danger">{error}</p>}
          <div className="max-h-64 overflow-y-auto">
            {LANGUAGES.map((lang) => (
              <button
                key={lang}
                onClick={() => translate(lang)}
                disabled={busy !== null}
                className="block w-full rounded-[12px] px-3 py-2 text-left text-sm text-fg transition-colors hover:bg-surface-raised disabled:opacity-60"
              >
                {lang}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
