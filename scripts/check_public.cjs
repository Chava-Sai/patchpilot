const { chromium, expect } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch();
  const report = {
    url: "https://patchpilot-chava-sai.vercel.app",
    widths: [],
    checks: [],
  };
  try {
    for (const width of [1440, 390]) {
      const context = await browser.newContext({
        viewport: { width, height: 1000 },
        reducedMotion: "reduce",
      });
      const page = await context.newPage();
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      await page.goto(report.url);
      await expect(page.locator(".repair-heading h2")).toHaveText(
        "A number mistaken for a docstring",
      );
      await expect(
        page.getByRole("button", { name: "New repair", exact: true }),
      ).toHaveCount(0);
      await expect(
        page.getByRole("button", { name: "Accept patch", exact: true }),
      ).toHaveCount(0);
      await page.getByRole("tab", { name: "Code change" }).press("ArrowRight");
      await expect(
        page.getByRole("tab", { name: /Test evidence/ }),
      ).toHaveAttribute("aria-selected", "true");
      await page.getByRole("tab", { name: "Code change" }).click();
      const audit = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze();
      expect(
        audit.violations.map((v) => ({
          id: v.id,
          targets: v.nodes.map((n) => n.target),
        })),
      ).toEqual([]);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      expect(errors).toEqual([]);
      await page.screenshot({
        path: `reports/screenshots/public-${width}.png`,
        fullPage: true,
      });
      await page.goto(report.url + "/?run=sympy__sympy-22714#workbench");
      await expect(page.locator(".result-status")).toHaveText(
        "Regression found",
      );
      await page
        .getByRole("button", { name: "Assistant revision", exact: true })
        .click();
      await expect(page.locator(".revision-summary")).toContainText(
        "26 extra checks",
      );
      await expect(page.locator(".phase-summary")).toContainText(
        "does not change the frozen model score",
      );
      expect(errors).toEqual([]);
      await expect(page).toHaveURL(/revision=assistant/);
      await page.reload();
      await expect(page.locator(".result-status")).toHaveText(
        "Assistant revision",
      );
      report.checks.push({
        test: "Separate geometry revision",
        width,
        passed: true,
      });
      report.widths.push(width);
      await context.close();
    }
    for (const path of [
      "/api/state",
      "/api/review",
      "/api/attempt",
      "/.patchpilot/github-app.json",
      "/.env",
    ]) {
      const response = await fetch(report.url + path);
      expect(response.status).toBe(404);
      report.checks.push({ path, status: response.status });
    }
    const forged = await fetch(report.url + "/api/webhook", {
      method: "POST",
      body: "{}",
    });
    expect(forged.status).toBe(401);
    const evidence = await (await fetch(report.url + "/evidence.json")).json();
    expect(evidence.token).toBeUndefined();
    report.checks.push(
      { test: "unsigned webhook denied", status: 401 },
      { test: "evidence has no session token", passed: true },
    );
    fs.writeFileSync(
      "reports/public-verification.json",
      JSON.stringify(report, null, 2),
    );
    console.log("Public UI, accessibility and exposure checks passed.");
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
