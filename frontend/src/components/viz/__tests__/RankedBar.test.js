import React from "react";
import { render, screen } from "@testing-library/react";

import RankedBar from "../RankedBar";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("RankedBar", () => {
  test("empty rows", () => {
    render(<RankedBar rows={emptyRows} framed={false} testid="rb" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<RankedBar rows={singleRow} framed={false} testid="rb" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<RankedBar rows={manySeries(8)} framed={false} testid="rb" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
