// Optional PNG preview with Playwright: node render_png.js in.svg out.png
let chromium;
try { ({ chromium } = require("playwright")); } catch (e) { process.exit(3); }
(async () => {
  const fs = require("fs");
  const [, , inp, out] = process.argv;
  const svg = fs.readFileSync(inp, "utf8");
  const m = svg.match(/width="([\d.]+)" height="([\d.]+)"/);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: Math.ceil(+m[1]), height: Math.ceil(+m[2]) }, deviceScaleFactor: 1.5 });
  await page.setContent(`<html><body style="margin:0">${svg}</body></html>`);
  await page.screenshot({ path: out, fullPage: true });
  await browser.close();
})().catch(() => process.exit(4));
