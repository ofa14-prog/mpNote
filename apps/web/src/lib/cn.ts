/**
 * Minimal className combiner. Filters out falsy values so conditional classes
 * read cleanly at call sites: cn("base", active && "active").
 */
export type ClassValue = string | number | false | null | undefined;

export function cn(...values: ClassValue[]): string {
  return values.filter(Boolean).join(" ");
}
