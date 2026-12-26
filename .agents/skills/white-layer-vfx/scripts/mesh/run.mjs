// node run.mjs <outDir>
import { chromium } from "playwright";
import { mkdirSync, writeFileSync, readFileSync } from "node:fs";

const out = process.argv[2] || "out";
mkdirSync(out + "/frames", { recursive: true });
const js = readFileSync("dist/bundle.js", "utf8");
const browser = await chromium.launch({
  executablePath: "/usr/bin/google-chrome",
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const page = await browser.newPage();
page.on("console", (m) => { if (m.type() === "error") console.log("PAGE:", m.text()); });
page.on("pageerror", (e) => console.log("PAGEERR:", e.message));
await page.setContent("<html><body style='margin:0'></body></html>");
await page.addScriptTag({ content: js });
await page.waitForFunction(() => window.ready);

const glb = await page.evaluate(() => window.exportGlb());
for (const k of ["crystal", "ribbon", "puff"]) {
  writeFileSync(`${out}/${k}.glb`, Buffer.from(glb[k], "base64"));
  console.log(k, "tris", glb[k + "_tris"]);
}

const rows = [
  [["crystals", "ice"], ["tornado", "wind"], ["explosion", "fire"]],
  [["crystals", "fire"], ["tornado", "poison"], ["explosion", "lightning"]],
];
const frames = await page.evaluate((o) => window.run(o), { rows, fps: 20, w: 320, h: 360 });
frames.forEach((d, i) =>
  writeFileSync(`${out}/frames/f${String(i).padStart(3, "0")}.jpg`, Buffer.from(d.split(",")[1], "base64")));
console.log("frames", frames.length);
await browser.close();
