import React from "react";
import { render, screen } from "@testing-library/react";

import RangeBar from "../RangeBar";
import { emptyRows, manySeries } from "../testUtils";

describe("RangeBar", () => {
  test("empty rows", () => {
    render(<RangeBar rows={emptyRows} framed={false} testid="rg" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<RangeBar rows={[{ name: "Alpha", p50: 10, p90: 20 }]} framed={false} testid="rg" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<RangeBar rows={manySeries(8)} framed={false} testid="rg" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
