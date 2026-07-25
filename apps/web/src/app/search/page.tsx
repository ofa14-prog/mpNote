import Link from "next/link";
import type { Metadata } from "next";

import { SearchView } from "@/components/search/SearchView";

export const metadata: Metadata = { title: "Search" };

export default async function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const { q } = await searchParams;

  return (
    <div className="space-y-8">
      <Link href="/" className="inline-flex items-center gap-1 text-sm text-muted hover:text-fg">
        <span aria-hidden="true">←</span> Home
      </Link>
      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight">Search notes</h1>
        <p className="text-muted">Find anything across your generated notes.</p>
      </div>
      <SearchView initialQuery={q ?? ""} />
    </div>
  );
}
