import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { Block } from "@/lib/types";

import { NoteRenderer } from "./NoteRenderer";
import { TableOfContents } from "./TableOfContents";

const blocks: Block[] = [
  { type: "heading", level: 1, text: "Overview" },
  { type: "paragraph", text: "Light becomes chemical energy." },
  { type: "list", ordered: true, items: ["Absorb light", "Split water"] },
  { type: "callout", variant: "definition", title: null, text: "Photosynthesis is a process." },
  { type: "heading", level: 2, text: "Details" },
];

describe("NoteRenderer", () => {
  it("renders headings, paragraphs, lists and callouts", () => {
    render(<NoteRenderer blocks={blocks} />);
    expect(screen.getByRole("heading", { name: "Overview" })).toBeInTheDocument();
    expect(screen.getByText("Light becomes chemical energy.")).toBeInTheDocument();
    expect(screen.getByText("Absorb light")).toBeInTheDocument();
    expect(screen.getByText("Definition")).toBeInTheDocument();
  });

  it("gives headings anchor ids for the TOC", () => {
    render(<NoteRenderer blocks={blocks} />);
    expect(screen.getByRole("heading", { name: "Overview" }).id).toBe("overview");
  });
});

describe("TableOfContents", () => {
  it("lists headings when there are at least two", () => {
    render(<TableOfContents blocks={blocks} />);
    const nav = screen.getByRole("navigation", { name: "Table of contents" });
    expect(nav).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Details" })).toHaveAttribute("href", "#details");
  });

  it("renders nothing for a single heading", () => {
    const { container } = render(
      <TableOfContents blocks={[{ type: "heading", level: 1, text: "Solo" }]} />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
