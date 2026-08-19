import React from "react";
import { render, screen } from "@testing-library/react";

import Pareto from "../Pareto";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Pareto", () => {
  test("empty rows", () => {
    render(<Pareto rows={emptyRows} framed={false} testid="pr" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Pareto rows={singleRow} framed={false} testid="pr" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("pr-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Pareto rows={manySeries(8)} framed={false} testid="pr" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
