import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";

const STUDIO_DIR = path.resolve("docs/central-illustration-studio");
const MIME = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".md": "text/plain; charset=utf-8",
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".mp4": "video/mp4",
  ".vtt": "text/vtt; charset=utf-8",
};

function startStaticServer() {
  return new Promise((resolve) => {
    const server = http.createServer((req, res) => {
      const reqPath = (req.url || "/").split("?")[0];
      const safeRel = reqPath === "/" ? "index.html" : reqPath.replace(/^\/+/, "");
      const filePath = path.resolve(STUDIO_DIR, safeRel);
      if (!filePath.startsWith(STUDIO_DIR) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.writeHead(404);
        res.end("Not found");
        return;
      }
      const ext = path.extname(filePath).toLowerCase();
      const mime = MIME[ext] || "application/octet-stream";
      const stat = fs.statSync(filePath);
      const range = req.headers.range;
      if (range && ext === ".mp4") {
        const m = /^bytes=(\d*)-(\d*)$/.exec(range);
        if (m) {
          const start = m[1] ? Number(m[1]) : 0;
          const end = m[2] ? Number(m[2]) : stat.size - 1;
          res.writeHead(206, {
            "Content-Range": `bytes ${start}-${end}/${stat.size}`,
            "Accept-Ranges": "bytes",
            "Content-Length": end - start + 1,
            "Content-Type": mime,
          });
          fs.createReadStream(filePath, { start, end }).pipe(res);
          return;
        }
      }
      res.writeHead(200, {
        "Content-Type": mime,
        "Content-Length": stat.size,
        "Accept-Ranges": ext === ".mp4" ? "bytes" : "none",
      });
      fs.createReadStream(filePath).pipe(res);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      resolve({ server, url: `http://127.0.0.1:${addr.port}/index.html` });
    });
  });
}

test.describe("MedStory v2 Central Illustration & Minigame Studio", () => {
  let serverInfo;

  test.beforeAll(async () => {
    serverInfo = await startStaticServer();
  });

  test.afterAll(async () => {
    if (serverInfo?.server) {
      await new Promise((r) => serverInfo.server.close(r));
    }
  });

  test("Zero external CDN calls + WCAG 2.2 AA across Clinician, Patient, Wireframe, List View, and 3 Minigames", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await ctx.newPage();
    const externalRequests = [];
    page.on("request", (req) => {
      const u = req.url();
      if (/^https?:\/\//.test(u) && !u.startsWith("http://127.0.0.1")) {
        externalRequests.push(u);
      }
    });

    await page.goto(serverInfo.url, { waitUntil: "networkidle" });
    await expect(page.locator("#draft-banner")).toBeVisible();

    let axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations, JSON.stringify(axe.violations)).toEqual([]);

    // Keyboard Tab/Enter/Escape popover test
    const zone1 = page.locator("#zone_baseline");
    await zone1.focus();
    await expect(page.locator("#hover-popover")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.locator("#hover-popover")).toBeHidden();
    await page.keyboard.press("Enter");
    await expect(page.locator("#drawer-tier")).toHaveText("MEASURED_STAT");

    // Toggle Patient Mode, v3 PREVIEW SETTINGS (Serif + 9:16), & Wireframe Animatic
    await page.locator("#btn-audience").click();
    await expect(page.locator("#btn-audience")).toContainText("Patient");
    await page.locator("#btn-typography").click();
    await expect(page.locator("body")).toHaveClass(/typography-serif/);
    await page.locator("#btn-aspect").click();
    await expect(page.locator("#visual-stage")).toHaveClass(/aspect-portrait/);
    await page.locator("#btn-wireframe").click();
    await expect(page.locator("#central-illustration")).toHaveClass(/wireframe-mode/);

    // Check v3 HyperFrames & Whisper Caption Audit tab renders
    await page.locator("#gov-tab-reav").click();
    await expect(page.locator("#gov-panel-reav")).toContainText("Whisper Caption Safety Gate");
    await expect(page.locator("#gov-panel-reav")).toContainText("Tier-1 Local HyperFrames");

    axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations, JSON.stringify(axe.violations)).toEqual([]);

    // Screen-Reader List View
    await page.locator("#btn-listview").click();
    await expect(page.locator("#sr-list")).toBeVisible();

    // All 3 minigame modes
    await page.locator("#tab-minigames").click();
    await expect(page.locator("#mg-sequencer-view")).toBeVisible();
    await page.locator("#mg-seq-cards button").nth(1).click();
    await expect(page.locator("#mg-seq-status")).toContainText("Step 1 locked");

    await page.locator("#mg-mode-sandbox").click();
    await expect(page.locator("#mg-sandbox-view")).toBeVisible();
    await page.locator("#sandbox-slider").fill("30");
    await page.locator("#sandbox-slider").dispatchEvent("input");
    await expect(page.locator("#sandbox-result")).toContainText("30 without it");

    await page.locator("#mg-mode-redflag").click();
    await expect(page.locator("#mg-redflag-view")).toBeVisible();
    await page.locator("#mg-rf-cards button").first().click();
    await expect(page.locator("#mg-rf-status")).toContainText("Correct");

    axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations, JSON.stringify(axe.violations)).toEqual([]);

    // BYOK sessionStorage save & clear
    await page.locator("#gov-tab-byok").click();
    await page.locator("#byok-key-input").fill("dummy-test-session-token");
    await page.locator("#phi-confirm-check").check();
    await page.locator("#btn-byok-save").click();
    await expect(page.locator("#byok-status")).toContainText("Session key saved");
    await page.locator("#btn-byok-clear").click();
    const cleared = await page.evaluate(() => sessionStorage.getItem("medstory_byok_api_key"));
    expect(cleared).toBeNull();

    expect(externalRequests).toEqual([]);
    await ctx.close();
  });

  test("375x812 mobile viewport has zero horizontal overflow and >=24px targets", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 375, height: 812 } });
    const page = await ctx.newPage();
    await page.goto(serverInfo.url, { waitUntil: "networkidle" });

    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);

    const smallButtons = await page.evaluate(() => {
      return Array.from(document.querySelectorAll("button"))
        .filter((el) => {
          const r = el.getBoundingClientRect();
          return r.width > 0 && r.height > 0 && (r.width < 24 || r.height < 24);
        })
        .map((el) => el.textContent?.trim());
    });
    expect(smallButtons).toEqual([]);
    await ctx.close();
  });

  test("SPRINT v3 case (?case=sprint) and PREVIEW SETTINGS studio pass WCAG 2.2 AA with zero CDN calls", async ({ browser }) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const page = await ctx.newPage();
    const externalRequests = [];
    page.on("request", (req) => {
      const u = req.url();
      if (/^https?:\/\//.test(u) && !u.startsWith("http://127.0.0.1")) {
        externalRequests.push(u);
      }
    });

    const sprintUrl = serverInfo.url.replace("index.html", "index.html?case=sprint");
    await page.goto(sprintUrl, { waitUntil: "load" });
    await expect(page.locator("#case-select")).toHaveValue("sprint");
    await expect(page.locator("#zone_risk_safety")).toBeVisible();
    await expect(page.locator("#svg-headline tspan")).toHaveCount(2);

    await page.locator("#gov-tab-reav").click();
    await expect(page.locator("#gov-panel-reav")).toContainText("Whisper Caption Safety Gate");
    await expect(page.locator("#gov-panel-reav video")).toBeVisible();
    await expect(page.locator("#gov-panel-reav img")).toBeVisible();

    let axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations, JSON.stringify(axe.violations)).toEqual([]);

    const previewUrl = serverInfo.url.replace("index.html", "preview.html");
    await page.goto(previewUrl, { waitUntil: "load" });
    await page.locator("#font-serif").click();
    await page.locator("#ratio-169").click();
    await page.locator("#next-beat").click();
    await expect(page.locator("#beat-title")).toContainText("Fewer Heart Events");
    await expect(page.locator("#cmd-box")).toContainText("--resolution landscape");
    await expect(page.locator("#hf-video")).toBeVisible();

    axe = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
    expect(axe.violations, JSON.stringify(axe.violations)).toEqual([]);

    await page.setViewportSize({ width: 375, height: 812 });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    expect(overflow).toBeLessThanOrEqual(1);

    expect(externalRequests).toEqual([]);
    await ctx.close();
  });
});
