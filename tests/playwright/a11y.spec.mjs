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

  test("A4 Printable Clinic Handout renders scannable QR SVG & passes axe-core WCAG 2.2 AA", async ({ page }) => {
    await page.goto(handoutUrl);
    await expect(page.locator("svg.clinic-qr-svg[role='img']")).toBeVisible();
    if (storyData.clinical_ir.evidence_completeness === "abstract_only") {
      await expect(page.locator(".abstract-only-banner")).toBeVisible();
    }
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
      const rtlScan = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      expect(rtlScan.violations).toEqual([]);
    }
  });
});
