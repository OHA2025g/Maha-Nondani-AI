import React from "react";
import { render, screen } from "@testing-library/react";

import SparkCell from "../SparkCell";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("SparkCell", () => {
  test("empty rows", () => {
    render(<SparkCell rows={emptyRows} testid="sp" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<SparkCell rows={singleRow} testid="sp" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("sp-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<SparkCell rows={manySeries(8)} testid="sp" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
