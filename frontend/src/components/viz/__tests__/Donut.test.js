import React from "react";
import { render, screen } from "@testing-library/react";

import Donut from "../Donut";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Donut", () => {
  test("empty rows", () => {
    render(<Donut rows={emptyRows} framed={false} testid="dn" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Donut rows={singleRow} framed={false} testid="dn" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("dn-chart")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Donut rows={manySeries(8)} framed={false} testid="dn" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
