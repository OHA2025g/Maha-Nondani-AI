import React from "react";
import { render, screen } from "@testing-library/react";

import Waterfall from "../Waterfall";
import { emptyRows } from "../testUtils";

describe("Waterfall", () => {
  test("empty rows", () => {
    render(<Waterfall rows={emptyRows} framed={false} testid="wf" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Waterfall rows={[{ step: "Gross", value: 10, kind: "add" }]} framed={false} testid="wf" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("wf-chart")).toBeInTheDocument();
  });

  test("preserves step order and caps without inventing Other", () => {
    const rows = Array.from({ length: 8 }, (_, i) => ({ step: `S${i}`, value: 10 - i, kind: "add" }));
    render(<Waterfall rows={rows} framed={false} testid="wf" maxCategories={6} />);
    expect(screen.queryByText("Other")).not.toBeInTheDocument();
    expect(screen.getByText("S0")).toBeInTheDocument();
    expect(screen.getByText("S5")).toBeInTheDocument();
    expect(screen.queryByText("S6")).not.toBeInTheDocument();
  });
});
