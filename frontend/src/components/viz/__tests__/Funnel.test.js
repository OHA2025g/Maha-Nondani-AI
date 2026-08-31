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

  test("caps stages by order without inventing Other", () => {
    render(<Funnel rows={manySeries(10)} framed={false} testid="fn" maxCategories={6} />);
    expect(screen.queryByText("Other")).not.toBeInTheDocument();
    expect(screen.getByTestId("fn-stage-0")).toBeInTheDocument();
    expect(screen.getByTestId("fn-stage-5")).toBeInTheDocument();
    expect(screen.queryByTestId("fn-stage-6")).not.toBeInTheDocument();
  });
});
