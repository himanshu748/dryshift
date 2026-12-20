import puppeteer from "puppeteer-core";
import fs from "fs";
const [chrome, out, base, iris, user, key] = process.argv.slice(2);
const sleep = ms => new Promise(r => setTimeout(r, ms));
const browser = await puppeteer.launch({ executablePath: chrome, args: ["--no-sandbox", "--force-device-scale-factor=1"] });
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
for (const view of ["floor", "lots", "suppliers", "briefing"]) {
  await page.goto(`${base}/#${view}`, { waitUntil: "networkidle0", timeout: 120000 });
  await sleep(5000);
  await page.screenshot({ path: `${out}/ds-${view}.png` });
  await page.screenshot({ path: `${out}/ds-${view}-full.png`, fullPage: true });
}
// DeepSeeWeb with Report Studio
await page.goto(`${iris}/dsw/index.html#/SC/DryShift/Monday.dashboard`, { waitUntil: "networkidle0", timeout: 120000 });
await sleep(3000);
await page.screenshot({ path: `${out}/dsw-login.png` });
if (await page.$("#dswLogin")) {
  await page.type("#dswLogin", user);
  await page.type("#dswPasword", key);
  const ns = await page.$("#ns");
  if (ns) { await ns.click({ clickCount: 3 }); await ns.type("SC"); }
  await page.click("#login");
  await sleep(9000);
}
await page.goto(`${iris}/dsw/index.html#/SC/DryShift/Monday.dashboard`, { waitUntil: "networkidle0", timeout: 120000 });
await sleep(9000);
await page.screenshot({ path: `${out}/dsw-dashboard.png` });
const btns = await page.$$("button, a");
for (const b of btns) {
  const t = await b.evaluate(e => (e.innerText || e.title || e.getAttribute("aria-label") || "").trim());
  if (/report studio/i.test(t)) { await b.click(); break; }
}
await sleep(9000);
await page.screenshot({ path: `${out}/dsw-studio.png` });
fs.writeFileSync(`${out}/dsw-studio.html`, await page.content());
await browser.close();
