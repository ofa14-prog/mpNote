import { describe, expect, it } from "vitest";

import { slugify } from "./slug";

describe("slugify", () => {
  it("lowercases and hyphenates", () => {
    expect(slugify("Sine and Cosine")).toBe("sine-and-cosine");
  });

  it("strips punctuation and collapses separators", () => {
    expect(slugify("What is  a Vector?!")).toBe("what-is-a-vector");
  });

  it("trims leading/trailing hyphens", () => {
    expect(slugify("  Intro  ")).toBe("intro");
  });
});
