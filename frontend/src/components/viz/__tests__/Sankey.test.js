import React from "react";
import { render, screen } from "@testing-library/react";

import Sankey from "../Sankey";
import { funnelToSankey } from "../utils";
import { emptyRows, manySeries, singleRow } from "../testUtils";

describe("Sankey", () => {
  test("empty rows", () => {
    render(<Sankey rows={emptyRows} framed={false} testid="sk" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("single row has no links", () => {
    render(<Sankey rows={singleRow} framed={false} testid="sk" />);
    expect(screen.getByTestId("viz-empty")).toBeInTheDocument();
  });

  test("consecutive stages draw nodes and a link", () => {
    const rows = [
      { stage: "Search", count: 100 },
      { stage: "Pay", count: 60 },
      { stage: "Visit", count: 40 },
    ];
    render(<Sankey rows={rows} framed={false} testid="sk" />);
    expect(screen.queryByTestId("viz-empty")).not.toBeInTheDocument();
    expect(screen.getByTestId("sk-node-0")).toBeInTheDocument();
    expect(screen.getByTestId("sk-link-0")).toBeInTheDocument();
    expect(screen.getByText("Search")).toBeInTheDocument();
  });

  test("funnelToSankey uses min of adjacent counts", () => {
    const { nodes, links } = funnelToSankey([
      { stage: "A", count: 80 },
      { stage: "B", count: 50 },
    ]);
    expect(nodes).toHaveLength(2);
    expect(links).toEqual([{ source: 0, target: 1, value: 50 }]);
  });

  test("folds more than 6 series to Other", () => {
    render(<Sankey rows={manySeries(8)} framed={false} testid="sk" />);
    expect(screen.getByText("Other")).toBeInTheDocument();
  });
});
