import React from "react";
import { render, screen } from "@testing-library/react";

import DivergingBar from "../DivergingBar";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("DivergingBar", () => {
  test("empty rows", () => {
    render(<DivergingBar rows={emptyRows} framed={false} testid="dv" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<DivergingBar rows={[{ name: "Alpha", value: -12 }]} framed={false} testid="dv" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("dv-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<DivergingBar rows={manySeries(8)} framed={false} testid="dv" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
