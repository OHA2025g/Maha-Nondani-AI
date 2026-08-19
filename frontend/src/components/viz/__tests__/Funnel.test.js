import React from "react";
import { render, screen } from "@testing-library/react";

import Funnel from "../Funnel";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Funnel", () => {
  test("empty rows", () => {
    render(<Funnel rows={emptyRows} framed={false} testid="fn" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Funnel rows={singleRow} framed={false} testid="fn" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Funnel rows={manySeries(8)} framed={false} testid="fn" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
