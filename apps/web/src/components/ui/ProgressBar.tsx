import { cn } from "@/lib/cn";

export interface ProgressBarProps {
  value: number; // 0..100
  label?: string;
  tone?: "accent" | "success" | "danger";
  className?: string;
}

const tones = {
  accent: "bg-accent",
  success: "bg-success",
  danger: "bg-danger",
};

export function ProgressBar({ value, label, tone = "accent", className }: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className={className}>
      <div
        className="h-2 w-full overflow-hidden rounded-pill bg-surface-raised"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label}
      >
        <div
          className={cn("h-full rounded-pill transition-[width] duration-500 ease-out", tones[tone])}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
