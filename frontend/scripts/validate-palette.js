#!/usr/bin/env node
/**
 * Contrast floor vs real card surfaces (dataviz.mdc): 2:1.
 * Light surface #FFFFFF · dark card #1A2440.
 * Diverging midpoint may sit near the surface (exempt).
 */
const fs = require("fs");
const path = require("path");

const CSS = path.join(__dirname, "..", "src", "index.css");
const FLOOR = 2;
const SURFACES = { light: "#FFFFFF", dark: "#1A2440" };
const SCALES = ["cat", "seq", "div"];
const EXEMPT = new Set(["--viz-div-mid"]);

function hexToRgb(hex) {
  const h = hex.replace("#", "").trim();
  const n = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  const v = parseInt(n, 16);
  return [(v >> 16) & 255, (v >> 8) & 255, v & 255];
}

function lin(c) {
  const x = c / 255;
  return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
}

function relLum(hex) {
  const [r, g, b] = hexToRgb(hex).map(lin);
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a, b) {
  const L1 = relLum(a);
  const L2 = relLum(b);
  const hi = Math.max(L1, L2);
  const lo = Math.min(L1, L2);
  return (hi + 0.05) / (lo + 0.05);
}

function block(css, selector) {
  const idx = css.indexOf(selector);
  if (idx < 0) throw new Error(`Missing ${selector}`);
  const start = css.indexOf("{", idx);
  let depth = 0;
  for (let i = start; i < css.length; i++) {
    if (css[i] === "{") depth++;
    else if (css[i] === "}") {
      depth--;
      if (depth === 0) return css.slice(start + 1, i);
    }
  }
  throw new Error(`Unclosed ${selector}`);
}

function tokens(blockText) {
  const out = {};
  const re = /(--viz-(?:cat|seq|div)-[\w-]+)\s*:\s*(#[0-9a-fA-F]{3,8})/g;
  let m;
  while ((m = re.exec(blockText))) out[m[1]] = m[2];
  return out;
}

const css = fs.readFileSync(CSS, "utf8");
const modes = {
  light: tokens(block(css, ":root")),
  dark: tokens(block(css, ".dark")),
};

let failed = 0;
for (const [mode, vars] of Object.entries(modes)) {
  const surface = SURFACES[mode];
  for (const scale of SCALES) {
    const keys = Object.keys(vars).filter((k) => k.startsWith(`--viz-${scale}-`));
    if (!keys.length) {
      console.error(`FAIL ${mode} missing scale ${scale}`);
      failed++;
      continue;
    }
    console.log(`OK ${mode} ${scale} (${keys.length} stops) vs ${surface}`);
    for (const k of keys) {
      if (EXEMPT.has(k)) {
        console.log(`  skip ${k} midpoint`);
        continue;
      }
      const ratio = contrast(vars[k], surface);
      const line = `  ${k} ${vars[k]} → ${ratio.toFixed(2)}:1`;
      if (ratio < FLOOR) {
        console.error(`FAIL ${line}`);
        failed++;
      } else {
        console.log(`OK ${line}`);
      }
    }
  }
}

if (failed) process.exit(1);
console.log("palette validator PASS");
