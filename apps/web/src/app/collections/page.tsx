import Link from "next/link";
import type { Metadata } from "next";

import { CollectionsManager } from "@/components/collections/CollectionsManager";
import { worker } from "@/lib/worker";
import type { CollectionSummary } from "@/lib/types";

export const metadata: Metadata = { title: "Collections" };

export default async function CollectionsPage() {
  let initial: CollectionSummary[] = [];
  try {
    initial = (await worker.listCollections()) as CollectionSummary[];
  } catch {
    initial = [];
  }

  return (
    <div className="space-y-8">
      <Link href="/" className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg">
        <span aria-hidden="true">←</span> Home
      </Link>
      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">Collections</h1>
        <p className="text-muted">Group related notes into projects.</p>
      </div>
      <CollectionsManager initial={initial} />
    </div>
  );
}
