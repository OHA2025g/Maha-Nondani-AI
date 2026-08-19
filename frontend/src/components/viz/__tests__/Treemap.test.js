import React from "react";
import { render, screen } from "@testing-library/react";

import Treemap from "../Treemap";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Treemap", () => {
  test("empty rows", () => {
    render(<Treemap rows={emptyRows} framed={false} testid="tm" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Treemap rows={singleRow} framed={false} testid="tm" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("tm-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Treemap rows={manySeries(8)} framed={false} testid="tm" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
