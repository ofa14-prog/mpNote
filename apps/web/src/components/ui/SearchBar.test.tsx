import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SearchBar } from "./SearchBar";

describe("SearchBar", () => {
  it("renders a searchbox with the given value", () => {
    render(<SearchBar value="sine" onChange={() => {}} />);
    expect(screen.getByRole("searchbox")).toHaveValue("sine");
  });

  it("shows a clear button only when there is a value", () => {
    const { rerender } = render(<SearchBar value="" onChange={() => {}} />);
    expect(screen.queryByLabelText("Clear search")).not.toBeInTheDocument();
    rerender(<SearchBar value="x" onChange={() => {}} onClear={() => {}} />);
    expect(screen.getByLabelText("Clear search")).toBeInTheDocument();
  });

  it("calls onClear when the clear button is pressed", () => {
    const onClear = vi.fn();
    render(<SearchBar value="x" onChange={() => {}} onClear={onClear} />);
    fireEvent.click(screen.getByLabelText("Clear search"));
    expect(onClear).toHaveBeenCalledOnce();
  });
});
