import React from "react";
import { render, screen } from "@testing-library/react";

import StackedBar from "../StackedBar";
import { emptyRows, stackRows } from "../testUtils";

describe("StackedBar", () => {
  test("empty rows", () => {
    render(<StackedBar rows={emptyRows} framed={false} testid="sb" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<StackedBar rows={[{ name: "Alpha", open: 3, closed: 1 }]} framed={false} testid="sb" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("sb-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<StackedBar rows={stackRows(8)} framed={false} testid="sb" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
