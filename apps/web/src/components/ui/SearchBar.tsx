import { forwardRef } from "react";

import { cn } from "@/lib/cn";

export interface SearchBarProps extends React.InputHTMLAttributes<HTMLInputElement> {
  onClear?: () => void;
}

export const SearchBar = forwardRef<HTMLInputElement, SearchBarProps>(function SearchBar(
  { className, value, onClear, ...props },
  ref,
) {
  return (
    <div className={cn("relative flex items-center", className)}>
      <SearchIcon className="pointer-events-none absolute left-4 h-4 w-4 text-faint" />
      <input
        ref={ref}
        type="search"
        role="searchbox"
        value={value}
        className={cn(
          "h-12 w-full rounded-pill border border-border-strong bg-surface pl-11 pr-11",
          "text-fg placeholder:text-faint outline-none transition-colors",
          "focus-visible:ring-2 focus-visible:ring-accent/60 focus-visible:ring-offset-2",
          "focus-visible:ring-offset-bg [&::-webkit-search-cancel-button]:hidden",
        )}
        {...props}
      />
      {value ? (
        <button
          type="button"
          onClick={onClear}
          aria-label="Clear search"
          className="absolute right-3 flex h-7 w-7 items-center justify-center rounded-pill text-faint transition-colors hover:bg-surface-raised hover:text-fg"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M6 6l12 12M18 6L6 18" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </button>
      ) : null}
    </div>
  );
});

function SearchIcon({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2" />
      <path d="M20 20l-3.5-3.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}
