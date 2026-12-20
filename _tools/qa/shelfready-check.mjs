// Scroll-overlap QA for shelfreadyapp.com guides: at every scroll step, no two in-flow content blocks may
// overlap and nothing but the site header may be sticky/fixed. --control pins each guide's h1 block (must fail).
import puppeteer from "puppeteer-core"; import fs from "node:fs"; import path from "node:path"; import { serve } from "./serve.mjs";
const CONTROL = process.argv.includes("--control");
const ROOT = "/Users/vladsteph/Developer/ShelfReady-Website"; const PORT = 4893;
const pages = [["/", "home"], ["/support.html", "home"], ["/ro/terms.html", "home"]];
for (const l of ["", "ro/", "de/", "fr/", "es/", "it/"]) { const d = path.join(ROOT, l, "guides"); if (!fs.existsSync(d)) continue; pages.push([`/${l}guides/`, "index"]);
  for (const x of fs.readdirSync(d)) if (fs.existsSync(path.join(d, x, "index.html"))) pages.push([`/${l}guides/${x}/`, "guide"]); }
const VPS = [{ name: "mobile", width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true }, { name: "desktop", width: 1440, height: 900 }];
function probe() {
  const BLOCK = "h1,h2,h3,p,li,ol,ul,figure,pre,table,details,summary,img,picture,[class*=card],[class*=step],[class*=faq]";
  const hdr = document.querySelector(".site-header"); const lab = (e) => e.tagName.toLowerCase() + (e.className ? "." + String(e.className).split(" ")[0] : "") + ` "${e.textContent.trim().slice(0, 30)}"`;
  const pinned = []; for (const e of document.querySelectorAll("body *")) { const p = getComputedStyle(e).position; if ((p === "sticky" || p === "fixed") && e !== hdr) pinned.push(lab(e)); }
  const oof = (el) => { for (let e = el; e && e !== document.body; e = e.parentElement) { const c = getComputedStyle(e); if (c.display === "none" || c.visibility === "hidden" || c.position === "absolute" || e.getAttribute("aria-hidden") === "true") return true; } return false; };
  const b = []; for (const el of document.querySelectorAll(BLOCK)) { if (hdr && hdr.contains(el)) continue; const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= innerHeight) continue; if (!el.checkVisibility({ opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true }) || oof(el)) continue; b.push({ el, r }); }
  const o = []; for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) { const a = b[i], c = b[j]; if (a.el.contains(c.el) || c.el.contains(a.el)) continue;
    const w = Math.min(a.r.right, c.r.right) - Math.max(a.r.left, c.r.left), h = Math.min(a.r.bottom, c.r.bottom) - Math.max(a.r.top, c.r.top); if (w > 1 && h > 1) o.push(lab(a.el) + " X " + lab(c.el)); }
  return { o, pinned, hz: document.documentElement.scrollWidth > innerWidth + 1 };
}
const server = await serve(ROOT, PORT);
const br = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true, args: ["--hide-scrollbars"] });
let fails = 0, steps = 0;
for (const vp of VPS) { const pg = await br.newPage(); await pg.setViewport(vp); await pg.emulateMediaFeatures([{ name: "prefers-reduced-motion", value: "reduce" }]);
  for (const [u, kind] of pages) { await pg.goto(`http://127.0.0.1:${PORT}${u}`, { waitUntil: "networkidle0" }); await pg.evaluate(() => document.fonts.ready);
    if (CONTROL && kind === "guide") await pg.evaluate(() => { const h = document.querySelector(".guide-head"); h.style.position = "sticky"; h.style.top = "0"; h.style.zIndex = 5; });
    const total = await pg.evaluate(() => document.documentElement.scrollHeight); const st = Math.round(vp.height * 0.6); let f = 0, n = 0; const seen = new Set();
    for (let y = 0; y < total - vp.height + st; y += st) { await pg.evaluate((t) => scrollTo(0, t), Math.min(y, total - vp.height)); await new Promise((r) => setTimeout(r, 80));
      const p = await pg.evaluate(probe); n++; if (p.o.length || p.pinned.length || p.hz) { f++; [...p.o, ...p.pinned, p.hz ? "HSCROLL" : ""].filter(Boolean).forEach((x) => seen.add(x)); } }
    steps += n; fails += f; console.log(`${vp.name.padEnd(7)} ${u.padEnd(48)} steps=${n} fail=${f} ${[...seen].slice(0, 3).join(" | ")}`); }
  await pg.close(); }
await br.close(); server.close(); console.log(`TOTAL steps=${steps} failing=${fails}`);
