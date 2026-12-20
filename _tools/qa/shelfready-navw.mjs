// Nav overflow check for shelfreadyapp.com: at every width 320..1440 the header row must fit and no page may scroll sideways.
import puppeteer from "puppeteer-core"; import { serve } from "./serve.mjs";
const ROOT = "/Users/vladsteph/Developer/ShelfReady-Website"; const PORT = 4897;
const pages = ["/", "/support.html", "/guides/", "/guides/etsy-photo-size/", "/ro/guides/", "/ro/guides/poze-pentru-vinted/", "/ro/privacy.html", ...process.argv.slice(2)];
const server = await serve(ROOT, PORT);
const br = await puppeteer.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", headless: true });
const pg = await br.newPage(); let bad = 0;
for (const u of pages) { for (let w = 320; w <= 1440; w += 10) { await pg.setViewport({ width: w, height: 800 }); if (w === 320) await pg.goto(`http://127.0.0.1:${PORT}${u}`, { waitUntil: "networkidle0" });
  const r = await pg.evaluate(() => { const bar = document.querySelector(".site-header .wrap"); const nav = document.querySelector(".site-header .nav"); const brand = document.querySelector(".site-header .brand");
    const b = bar.getBoundingClientRect(), n = nav.getBoundingClientRect(), br = brand.getBoundingClientRect();
    const links = [...nav.querySelectorAll("a")].filter(a => a.offsetParent).map(a => a.textContent.trim());
    return { over: n.right > b.right + 1 || br.right > n.left || n.height > 60 || document.documentElement.scrollWidth > innerWidth + 1, links }; });
  if (r.over) { bad++; console.log("OVERFLOW", u, w, r.links.join("|")); } } }
await br.close(); server.close(); console.log("nav overflow failures:", bad);
