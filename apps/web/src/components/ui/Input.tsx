import { forwardRef } from "react";

import { cn } from "@/lib/cn";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  invalid?: boolean;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { className, invalid, ...props },
  ref,
) {
  return (
    <input
      ref={ref}
      aria-invalid={invalid || undefined}
      className={cn(
        "h-12 w-full rounded-pill border bg-surface px-5 text-fg placeholder:text-faint",
        "transition-colors duration-150 outline-none",
        "focus-visible:ring-2 focus-visible:ring-accent/60 focus-visible:ring-offset-2",
        "focus-visible:ring-offset-bg disabled:opacity-50",
        invalid ? "border-danger focus-visible:ring-danger/50" : "border-border-strong",
        className,
      )}
      {...props}
    />
  );
});
