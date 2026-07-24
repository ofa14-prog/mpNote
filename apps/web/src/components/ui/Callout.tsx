import { cn } from "@/lib/cn";

type Variant = "note" | "warning" | "definition";

const styles: Record<Variant, { box: string; label: string }> = {
  note: { box: "border-border bg-surface-raised", label: "text-muted" },
  warning: { box: "border-warning/40 bg-warning/5", label: "text-warning" },
  definition: { box: "border-accent/30 bg-accent-soft", label: "text-accent" },
};

const defaultLabels: Record<Variant, string> = {
  note: "Note",
  warning: "Warning",
  definition: "Definition",
};

export function Callout({
  variant = "note",
  title,
  children,
  className,
}: {
  variant?: Variant;
  title?: string | null;
  children: React.ReactNode;
  className?: string;
}) {
  const s = styles[variant];
  return (
    <aside className={cn("rounded-card border px-4 py-3", s.box, className)}>
      <p className={cn("mb-1 text-xs font-semibold uppercase tracking-wide", s.label)}>
        {title || defaultLabels[variant]}
      </p>
      <div className="text-[0.95rem] leading-relaxed text-fg">{children}</div>
    </aside>
  );
}
