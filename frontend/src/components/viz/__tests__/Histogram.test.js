import React from "react";
import { render, screen } from "@testing-library/react";

import Histogram from "../Histogram";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Histogram", () => {
  test("empty rows", () => {
    render(<Histogram rows={emptyRows} framed={false} testid="hg" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Histogram rows={singleRow} framed={false} testid="hg" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("hg-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Histogram rows={manySeries(8)} framed={false} testid="hg" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
