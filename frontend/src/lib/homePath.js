/** Landing path after login. DIG/JDR/SRO use scoped Command Centres. */

export function homePathForRole(role) {
  if (role === "DIG") return "/division";
  if (role === "JDR") return "/district";
  if (role === "SRO") return "/sro";
  return "/";
}

export function isDivisionCommandPath(pathname) {
  return pathname === "/division" || (pathname || "").startsWith("/division/");
}

export function isDistrictCommandPath(pathname) {
  return pathname === "/district" || (pathname || "").startsWith("/district/");
}

export function isSroCommandPath(pathname) {
  return pathname === "/sro" || (pathname || "").startsWith("/sro/");
}
