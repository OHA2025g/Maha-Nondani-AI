import React from "react";
import { render, screen } from "@testing-library/react";

import Bullet from "../Bullet";
import { emptyRows, manySeries } from "../testUtils";

describe("Bullet", () => {
  test("empty rows", () => {
    render(<Bullet rows={emptyRows} framed={false} testid="bu" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(<Bullet rows={[{ name: "Alpha", value: 40, target: 80, bandLow: 20, bandHigh: 60 }]} framed={false} testid="bu" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByText("Alpha")).toBeInTheDocument();
  });

  test("folds more than 6 series to Other", () => {
    render(<Bullet rows={manySeries(8)} framed={false} testid="bu" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
