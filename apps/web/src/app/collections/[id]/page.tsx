import Link from "next/link";
import { notFound } from "next/navigation";
import type { Metadata } from "next";

import { CollectionDetail } from "@/components/collections/CollectionDetail";
import { WorkerError, worker } from "@/lib/worker";
import type { Collection } from "@/lib/types";

async function load(id: string): Promise<Collection | null> {
  try {
    return (await worker.getCollection(id)) as Collection;
  } catch (e) {
    if (e instanceof WorkerError && e.status === 404) return null;
    throw e;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ id: string }>;
}): Promise<Metadata> {
  const { id } = await params;
  const collection = await load(id).catch(() => null);
  return { title: collection?.name ?? "Collection" };
}

export default async function CollectionPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const collection = await load(id);
  if (!collection) notFound();

  return (
    <div className="space-y-8">
      <Link
        href="/collections"
        className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg"
      >
        <span aria-hidden="true">←</span> Collections
      </Link>
      <h1 className="text-2xl font-semibold tracking-tight">{collection.name}</h1>
      <CollectionDetail collection={collection} />
    </div>
  );
}
