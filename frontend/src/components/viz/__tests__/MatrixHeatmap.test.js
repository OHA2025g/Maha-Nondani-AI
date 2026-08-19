import React from "react";
import { render, screen } from "@testing-library/react";

import MatrixHeatmap from "../MatrixHeatmap";
import { emptyRows, matrixRows } from "../testUtils";

describe("MatrixHeatmap", () => {
  test("empty rows", () => {
    render(<MatrixHeatmap rows={emptyRows} framed={false} testid="mh" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<MatrixHeatmap rows={[{ row: "R1", col: "C1", value: 5 }]} framed={false} testid="mh" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("R1")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<MatrixHeatmap rows={matrixRows(8)} framed={false} testid="mh" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
