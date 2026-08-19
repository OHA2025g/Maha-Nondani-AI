const React = require("react");

function Link({ children, to, ...rest }) {
  return React.createElement("a", { href: typeof to === "string" ? to : "#", ...rest }, children);
}

module.exports = {
  useNavigate: () => jest.fn(),
  useLocation: () => ({ pathname: "/", search: "", hash: "", state: null }),
  useParams: () => ({}),
  Link,
  NavLink: Link,
  BrowserRouter: ({ children }) => React.createElement(React.Fragment, null, children),
  MemoryRouter: ({ children }) => React.createElement(React.Fragment, null, children),
  Routes: ({ children }) => React.createElement(React.Fragment, null, children),
  Route: () => null,
};
