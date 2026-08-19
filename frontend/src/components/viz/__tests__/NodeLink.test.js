import React from "react";
import { render, screen } from "@testing-library/react";

import NodeLink from "../NodeLink";
import { emptyRows, nodeRows } from "../testUtils";

describe("NodeLink", () => {
  test("empty rows", () => {
    render(<NodeLink rows={emptyRows} framed={false} testid="nl" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<NodeLink rows={[{ id: "a", label: "Alpha", name: "Alpha" }]} framed={false} testid="nl" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<NodeLink rows={nodeRows(8)} framed={false} testid="nl" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
