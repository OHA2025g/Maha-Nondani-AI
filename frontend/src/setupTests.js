import "@testing-library/jest-dom";

/**
 * Stub Recharts for jsdom — avoid ResponsiveContainer sizing and
 * surface category names (incl. "Other") as plain text for assertions.
 */
jest.mock("recharts", () => {
  const React = require("react");

  function Labels({ data }) {
    return React.createElement(
      "div",
      { "data-testid": "recharts-labels" },
      (Array.isArray(data) ? data : []).map((d, i) =>
        React.createElement(
          "span",
          { key: i, "data-testid": `recharts-label-${i}` },
          d?.name ?? d?.step ?? d?.bucket ?? d?.label ?? "",
        ),
      ),
    );
  }

  const Chart = ({ data, children }) =>
    React.createElement(
      "div",
      { "data-testid": "recharts-chart" },
      React.createElement(Labels, { data }),
      children,
    );

  const Null = () => null;
  const Pass = ({ children }) => React.createElement(React.Fragment, null, children);

  return {
    ResponsiveContainer: ({ children }) =>
      React.createElement("div", { style: { width: 400, height: 200 } }, children),
    BarChart: Chart,
    LineChart: Chart,
    AreaChart: Chart,
    ComposedChart: Chart,
    PieChart: Pass,
    Pie: ({ data, children }) => React.createElement(Chart, { data }, children),
    Treemap: ({ data }) => React.createElement(Labels, { data }),
    Bar: Null,
    Line: Null,
    Area: Null,
    XAxis: Null,
    YAxis: Null,
    CartesianGrid: Null,
    Tooltip: Null,
    Legend: Null,
    Cell: Null,
    ReferenceLine: Null,
  };
});
