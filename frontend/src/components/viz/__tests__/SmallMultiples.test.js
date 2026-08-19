import React from "react";
import { render, screen } from "@testing-library/react";

import SmallMultiples from "../SmallMultiples";
import { emptyRows } from "../testUtils";

describe("SmallMultiples", () => {
  test("empty rows", () => {
    render(<SmallMultiples rows={emptyRows} framed={false} testid="sm" renderSeries={() => null} />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row", () => {
    render(
      <SmallMultiples
        rows={[{ id: "a", name: "Alpha", rows: [{ value: 1 }] }]}
        framed={false}
        testid="sm"
        renderSeries={({ name }) => <span>{name}</span>}
      />,
    );
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("sm-cell-0")).toBeInTheDocument();
    expect(screen.getAllByText("Alpha").length).toBeGreaterThan(0);
  });

  test("folds more than 6 series to Other", () => {
    const rows = Array.from({ length: 8 }, (_, i) => ({
      id: `s${i}`,
      name: `Series ${i + 1}`,
      rows: [{ value: i + 1 }],
    }));
    render(
      <SmallMultiples
        rows={rows}
        framed={false}
        testid="sm"
        renderSeries={({ name }) => <span>{name}-cell</span>}
      />,
    );
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
