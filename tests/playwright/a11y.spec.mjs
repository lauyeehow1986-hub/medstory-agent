import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";

const bundleDir = path.resolve(process.env.MEDSTORY_BUNDLE_DIR || "dist/demo");
const indexUrl = pathToFileURL(path.join(bundleDir, "index.html")).href;
const handoutUrl = pathToFileURL(path.join(bundleDir, "handout.html")).href;
const storyData = JSON.parse(fs.readFileSync(path.join(bundleDir, "story-data.json"), "utf8"));

test.describe("MedStory v0.6 Zero-CDN Offline, Clinic Handout, WCAG 2.2 AA & Dyslexia Gate", () => {
  test("Zero external CDN requests in offline mode + Zero axe-core WCAG 2.2 AA violations", async ({ page }) => {
    const externalRequests = [];
    page.on("request", (req) => {
      if (req.url().startsWith("http://") || req.url().startsWith("https://")) {
        externalRequests.push(req.url());
      }
    });

    await page.goto(indexUrl);
    expect(externalRequests).toEqual([]);

    const plainScan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(plainScan.violations).toEqual([]);

    await page.click("#toggle-easy-read");
    const svgPictograms = await page.locator(".pictogram-svg-slot svg").count();
    expect(svgPictograms).toBeGreaterThan(0);

    const easyScan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(easyScan.violations).toEqual([]);
  });

  test("A4 Printable Clinic Handout renders scannable QR SVG, CSP-safe print btn & passes axe-core WCAG 2.2 AA", async ({ page }) => {
    const cspErrors = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") cspErrors.push(msg.text());
    });
    page.on("pageerror", (err) => cspErrors.push(String(err)));

    await page.goto(handoutUrl);
    await expect(page.locator("svg.clinic-qr-svg[role='img']")).toBeVisible();
    if (storyData.clinical_ir.evidence_completeness === "abstract_only") {
      await expect(page.locator(".abstract-only-banner")).toBeVisible();
    }
    await page.evaluate(() => {
      window.__printed = false;
      window.print = () => { window.__printed = true; };
    });
    await page.click("#print-handout-btn");
    const printed = await page.evaluate(() => window.__printed === true);
    expect(printed).toBe(true);
    expect(cspErrors).toEqual([]);

    const handoutScan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(handoutScan.violations).toEqual([]);
  });

  test("v0.6 Cohort Demographics, Continuous MCID Gauge & Funding/COI cards render accessibly", async ({ page }) => {
    await page.goto(indexUrl);
    if (storyData.clinical_ir.evidence_completeness === "abstract_only") {
      await expect(page.locator(".abstract-only-banner")).toBeVisible();
    }
    if (storyData.clinical_ir.cohort_demographics) {
      await expect(page.locator("#cohort-heading")).toBeVisible();
    }
    if (storyData.clinical_ir.funding_and_coi) {
      await expect(page.locator("#funding-heading")).toBeVisible();
    }
    if ((storyData.clinical_ir.continuous_outcomes || []).length > 0) {
      await expect(page.locator(".mcid-gauge-svg[role='img']").first()).toBeVisible();
    }
  });

  test("Time-Horizon Scrubber updates baseline risk & displays extrapolation disclosure", async ({ page }) => {
    await page.goto(indexUrl);
    const horizons = storyData.clinical_ir.primary_outcome.time_horizons || [];
    test.skip(horizons.length === 0, "Bundle has no projected time horizons");
    const lastLabel = horizons[horizons.length - 1].label;
    const yrBtn = page.locator(".horizon-btn", { hasText: lastLabel });
    await expect(yrBtn).toBeVisible();
    await yrBtn.click();
    await expect(page.locator("#horizon-extrapolation-note")).toBeVisible();
    const note = await page.locator("#horizon-extrapolation-note").textContent();
    expect(note.length).toBeGreaterThan(10);
  });

  test("WCAG 1.4.12 Wide Dyslexia Spacing & Reduced Motion cause zero horizontal overflow", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(indexUrl);
    await page.click("#toggle-dyslexia");
    await page.click("#toggle-motion");
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth
    );
    expect(overflow).toBe(false);
  });

  test("Icon array responds to ArrowRight keyboard probing & Arabic RTL passes axe-core", async ({ page }) => {
    await page.goto(indexUrl);
    await page.focus("#d3-icon-array");
    await page.keyboard.press("ArrowRight");
    const readout = await page.locator("#icon-array-live-cell").textContent();
    expect(readout).toContain("Person 2 of 100");

    const hasArabic = await page.locator('#locale-select option[value="ar"]').count();
    if (hasArabic > 0) {
      await page.selectOption("#locale-select", "ar");
      const dir = await page.evaluate(() => document.documentElement.dir);
      expect(dir).toBe("rtl");

      await page.focus("#d3-icon-array");
      await page.keyboard.press("Home");
      const box0 = await page.locator("#d3-icon-array .icon-cell-focused").boundingBox();
      await page.keyboard.press("ArrowLeft");
      const box1 = await page.locator("#d3-icon-array .icon-cell-focused").boundingBox();
      expect(box0).not.toBeNull();
      expect(box1).not.toBeNull();
      expect(box1.x).toBeLessThan(box0.x);
      const arReadout = await page.locator("#icon-array-live-cell").textContent();
      expect(arReadout).toContain("2");
      await page.keyboard.press("Home");

      const rtlScan = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(rtlScan.violations).toEqual([]);
    }
  });

  test("zh-Hans full UI localization, full-width mobile cards & Dyslexia Video Explainer pass WCAG 2.2 AA", async ({ page }) => {
    const hasZh = fs.existsSync(path.join(bundleDir, "story-data.json"))
      && Boolean((storyData.bundles || {})["zh-Hans"]);
    test.skip(!hasZh, "Bundle does not include zh-Hans locale");

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(indexUrl);
    await page.selectOption("#locale-select", "zh-Hans");
    await page.click("#toggle-easy-read");
    await page.click("#toggle-dyslexia");

    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth
    );
    expect(overflow).toBe(false);

    const toolbarPos = await page.locator("#a11y-toolbar").evaluate((el) => getComputedStyle(el).position);
    expect(toolbarPos).toBe("static");

    const heroBox = await page.locator(".hero-card").boundingBox();
    expect(heroBox).not.toBeNull();
    expect(heroBox.width).toBeGreaterThanOrEqual(320);

    await expect(page.locator("#lbl-study-type")).toContainText("研究类型");
    await expect(page.locator("#video-explainer-heading")).toContainText("故事板");
    await expect(page.locator("#mechanism-heading")).toContainText("作用机制");
    await expect(page.locator("#doctor-heading")).toContainText("医生");
    await expect(page.locator("#handout-link")).toHaveAttribute("href", "handout_zh-Hans.html");
    await expect(page.locator("#locale-select")).toHaveAttribute("aria-label", "选择语言");
    await expect(page.locator("#meta-strip")).toHaveAttribute("aria-label", "研究概览");
    await expect(page.locator("#guided-video-stage")).toHaveAttribute("aria-label", /讲解播放器|故事板/);
    await expect(page.locator("#safety-audit-summary")).toContainText("安全");
    const auditText = await page.locator("#safety-audit-list").textContent();
    expect(auditText).not.toContain("abstract_only");
    expect(auditText).not.toContain("clean");

    await expect(page.locator("#guided-visual-canvas svg").first()).toBeVisible();
    const beatDotCount = await page.locator("#guided-beat-rail .guided-beat-dot").count();
    expect(beatDotCount).toBeGreaterThanOrEqual(5);

    const guidedLabelText = await page.locator("#guided-slide-text").textContent();
    const guidedCueText = await page.locator("#guided-caption-box").textContent();
    expect(guidedLabelText.trim()).not.toBe(guidedCueText.trim());

    await page.click("#btn-guided-captions");
    await expect(page.locator("#guided-caption-box")).toBeHidden();
    await page.click("#btn-guided-captions");
    await expect(page.locator("#guided-caption-box")).toBeVisible();

    if ((storyData.video_files || {})["zh-Hans"]) {
      await page.click("#video-mp4-drawer-summary");
      await expect(page.locator("#medstory-explainer-video")).toHaveAttribute("src", storyData.video_files["zh-Hans"]);
      const vttSrc = await page.locator("#medstory-video-vtt").getAttribute("src");
      expect(vttSrc).toBeTruthy();
    }

    if (storyData.clinical_ir.evidence_completeness === "abstract_only") {
      await expect(page.locator("#abstract-only-banner")).toContainText("摘要");
      await expect(page.locator("#abstract-only-banner")).toHaveAttribute("aria-label", /摘要/);
    }

    await page.click("#btn-guided-next");
    await expect(page.locator("#guided-slide-kicker")).toContainText("2");

    const zhScan = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
      .analyze();
    expect(zhScan.violations).toEqual([]);

    const zhHandoutPath = path.join(bundleDir, "handout_zh-Hans.html");
    if (fs.existsSync(zhHandoutPath)) {
      await page.goto(pathToFileURL(zhHandoutPath).href);
      const htmlLang = await page.evaluate(() => document.documentElement.lang);
      expect(htmlLang).toBe("zh-Hans");
      const zhHandoutText = await page.locator("body").textContent();
      expect(zhHandoutText).toContain("核心要点");
      expect(zhHandoutText).not.toContain("Key Takeaways");
      const handoutScan = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(handoutScan.violations).toEqual([]);
    }
  });

  test("All contrast themes pass WCAG 2.2 AA & SVG diagram text stays inside node boxes across all locales", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(indexUrl);

    const locales = Object.keys(storyData.bundles || { en: true });
    for (const loc of locales) {
      await page.selectOption("#locale-select", loc);

      const svgOutOfBounds = await page.evaluate(() => {
        const svg = document.querySelector("#mechanism-svg-wrap svg");
        if (!svg) return [];
        const issues = [];
        svg.querySelectorAll("g.mech-node").forEach((g) => {
          const box = g.querySelector("rect").getBBox();
          g.querySelectorAll("text").forEach((t) => {
            const tb = t.getBBox();
            if (tb.x < box.x - 1 || tb.x + tb.width > box.x + box.width + 1) {
              issues.push({ txt: t.textContent, x: tb.x, r: tb.x + tb.width, boxX: box.x, boxR: box.x + box.width });
            }
          });
        });
        return issues;
      });
      expect(svgOutOfBounds).toEqual([]);

      if (loc === "en" || loc === "zh-Hans") {
        for (const theme of ["pastel-blue", "high-contrast"]) {
          await page.selectOption("#theme-select", theme);
          const scan = await new AxeBuilder({ page })
            .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
            .analyze();
          expect(scan.violations).toEqual([]);
        }
        await page.selectOption("#theme-select", "cream");
      }
    }
  });

  test("Zero horizontal overflow across ALL locales at 390x844 (Easy Read + Wide Dyslexia + High Contrast) and 320x568 Reflow (including handouts)", async ({ page }) => {
    const locales = Object.keys(storyData.bundles || { en: true });

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(indexUrl);
    await page.click("#toggle-easy-read");
    await page.click("#toggle-dyslexia");
    await page.selectOption("#theme-select", "high-contrast");
    for (const loc of locales) {
      await page.selectOption("#locale-select", loc);
      const overflow390 = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth
      );
      expect(overflow390).toBe(false);
    }

    await page.setViewportSize({ width: 320, height: 568 });
    await page.selectOption("#theme-select", "cream");
    for (const loc of locales) {
      await page.selectOption("#locale-select", loc);
      const overflow320 = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth
      );
      expect(overflow320).toBe(false);
    }

    const handoutFiles = new Set(["handout.html", ...Object.values(storyData.handout_files || {})]);
    for (const hFile of handoutFiles) {
      const hPath = path.join(bundleDir, hFile);
      if (fs.existsSync(hPath)) {
        await page.goto(pathToFileURL(hPath).href);
        const hOverflow = await page.evaluate(
          () => document.documentElement.scrollWidth > document.documentElement.clientWidth
        );
        expect(hOverflow).toBe(false);
      }
    }
  });
});
