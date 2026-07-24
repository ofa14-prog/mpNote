import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Button } from "./Button";

describe("Button", () => {
  it("renders its label", () => {
    render(<Button>Generate notes</Button>);
    expect(screen.getByRole("button", { name: "Generate notes" })).toBeInTheDocument();
  });

  it("is disabled and busy while loading", () => {
    render(<Button loading>Working</Button>);
    const button = screen.getByRole("button");
    expect(button).toBeDisabled();
    expect(button).toHaveAttribute("aria-busy", "true");
  });

  it("uses the pill radius by default", () => {
    render(<Button>Go</Button>);
    expect(screen.getByRole("button").className).toContain("rounded-pill");
  });
});
