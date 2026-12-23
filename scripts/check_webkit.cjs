const { webkit, expect } = require("@playwright/test");
const fs = require("node:fs");
async function check(base) {
  const browser = await webkit.launch();
  const results = {
    base,
    engine: "WebKit",
    version: browser.version(),
    checks: [],
  };
  try {
    for (const width of [320, 390, 768, 1440]) {
      const touch = width <= 768;
      const page = await browser.newPage({
        viewport: { width, height: 900 },
        isMobile: touch,
        hasTouch: touch,
        reducedMotion: "reduce",
      });
      page.setDefaultTimeout(12000);
      const errors = [];
      page.on("pageerror", (e) => errors.push(e.message));
      const fits = async () =>
        expect(
          await page.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth,
          ),
        ).toBe(true);
      await page.goto(base + "/?preview");
      await expect(page.locator(".repair-heading h2")).toHaveText(
        "A number mistaken for a docstring",
      );
      await page.evaluate(() => document.fonts.ready);
      await fits();
      await page.screenshot({
        path: "reports/screenshots/webkit-" + width + ".png",
        fullPage: true,
      });
      await page.getByRole("button", { name: "Split", exact: true }).click();
      await expect(page.getByLabel("After source")).toContainText("isinstance");
      await fits();
      await page.getByRole("button", { name: "Open command menu" }).click();
      await page.getByRole("searchbox").fill("22714");
      await page
        .getByRole("dialog")
        .getByRole("button", { name: /Real points/ })
        .click();
      await expect(page.locator(".result-status")).toHaveText(
        "Regression found",
      );
      await page
        .getByRole("button", { name: "Assistant revision", exact: true })
        .click();
      await expect(page).toHaveURL(/revision=assistant/);
      await page.reload();
      await expect(page.locator(".revision-summary")).toContainText(
        "26 extra checks",
      );
      await fits();
      await page.getByRole("tab", { name: /Test evidence/ }).click();
      const last = page.locator(".test-row").last();
      await last.locator("summary").click();
      await expect(last.locator("pre")).toBeVisible();
      await expect(last).toContainText("imaginary coordinate");
      await fits();
      await page.goto(base + "/research-report.html");
      await page.evaluate(() => document.fonts.ready);
      await fits();
      if (touch)
        await page
          .getByText("On this page", { exact: true })
          .filter({ visible: true })
          .click();
      await page.getByRole("link", { name: "What the tests missed" }).click();
      await expect(page).toHaveURL(/#what-the-tests-missed$/);
      expect(errors).toEqual([]);
      results.checks.push({
        width,
        touch,
        split: true,
        find: true,
        revision: true,
        extraCheck: true,
        reportIndex: true,
        overflow: false,
        errors,
      });
      console.log("Verified WebKit", width);
      await page.close();
    }
    fs.writeFileSync(
      process.argv.includes("--local")
        ? "reports/screenshots/webkit-local.json"
        : "reports/webkit-verification.json",
      JSON.stringify(results, null, 2) + "\n",
    );
  } finally {
    await browser.close();
  }
}
async function main() {
  if (!process.argv.includes("--local"))
    return check(
      process.env.PATCHPILOT_UI_URL ||
        "https://patchpilot-chava-sai.vercel.app",
    );
  // Serve this checkout only. CI never relies on whichever version is live.
  const { preview } = await import("vite");
  const site = await preview({
    preview: { host: "127.0.0.1", port: 0, open: false },
  });
  try {
    await check("http://127.0.0.1:" + site.httpServer.address().port);
  } finally {
    await site.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
