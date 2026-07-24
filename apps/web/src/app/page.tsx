import Link from "next/link";

import { Composer } from "@/components/Composer";
import { Badge } from "@/components/ui/Badge";
import { Card } from "@/components/ui/Card";
import { worker } from "@/lib/worker";
import type { NoteSummary } from "@/lib/types";

export default async function HomePage() {
  const recent = await safeRecent();

  return (
    <div className="space-y-14">
      <section className="space-y-5">
        <Badge tone="accent">Video → premium notes</Badge>
        <h1 className="text-balance text-3xl font-semibold tracking-tight sm:text-4xl">
          Turn any video into notes worth keeping.
        </h1>
        <p className="max-w-xl text-lg leading-relaxed text-muted">
          myNote reads a video&rsquo;s transcript and rewrites it as clean, structured
          documentation — faithful to the source, never a raw transcript dump.
        </p>
        <Composer />
      </section>

      {recent.length > 0 && (
        <section className="space-y-4">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-faint">Recent notes</h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {recent.map((note) => (
              <li key={note.id}>
                <Link href={`/notes/${note.id}`} className="block">
                  <Card interactive className="h-full p-4">
                    <p className="line-clamp-2 font-medium text-fg">{note.title}</p>
                    <p className="mt-2 text-xs text-faint">
                      {note.author ? `${note.author} · ` : ""}
                      {note.provider}
                    </p>
                  </Card>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}

async function safeRecent(): Promise<NoteSummary[]> {
  try {
    return (await worker.listNotes(6)) as NoteSummary[];
  } catch {
    // Worker may be starting up; the home page still works without history.
    return [];
  }
}
