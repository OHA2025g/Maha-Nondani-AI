import React from "react";
import { render, screen } from "@testing-library/react";

import Waterfall from "../Waterfall";
import { emptyRows, manySeries } from "../testUtils";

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

  test("folds more than 6 series to Other", () => {
    render(<Waterfall rows={manySeries(8)} framed={false} testid="wf" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
