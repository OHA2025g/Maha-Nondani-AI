import React from "react";
import { render, screen } from "@testing-library/react";

import Timeline from "../Timeline";
import { emptyRows, manySeries } from "../testUtils";

describe("Timeline", () => {
  test("empty rows", () => {
    render(<Timeline rows={emptyRows} framed={false} testid="tl" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Timeline rows={[{ name: "Alpha", date: "2025-01-15", value: 1 }]} framed={false} testid="tl" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Timeline rows={manySeries(8)} framed={false} testid="tl" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
