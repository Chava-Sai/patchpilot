const { chromium, expect } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
const fs = require("node:fs");
(async () => {
  const b = await chromium.launch();
  const report = { checks: [], consoleErrors: [], policyViolations: [] };
  try {
    for (const mobile of [false, true]) {
      const c = await b.newContext({
        viewport: { width: mobile ? 320 : 1440, height: 1000 },
        hasTouch: mobile,
        isMobile: mobile,
        reducedMotion: "reduce",
      });
      const p = await c.newPage();
      p.on("console", (m) => {
        if (m.type() === "error") report.consoleErrors.push(m.text());
      });
      p.on("pageerror", (e) => report.consoleErrors.push(e.message));
      await p.addInitScript(() => {
        window.__csp = [];
        document.addEventListener("securitypolicyviolation", (e) =>
          window.__csp.push({
            directive: e.violatedDirective,
            uri: e.blockedURI,
          }),
        );
      });
      await p.goto(
        (process.env.PATCHPILOT_UI_URL || "http://127.0.0.1:8765") +
          "/?preview",
      );
      await p.locator(".repair-heading h2").waitFor();
      await p
        .getByRole("button", { name: "Open command menu", exact: true })
        .click();
      await expect(
        p.getByRole("searchbox", { name: "Find an issue" }),
      ).toBeFocused();
      const audit = await new AxeBuilder({ page: p })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze();
      expect(
        audit.violations.map((v) => ({
          id: v.id,
          nodes: v.nodes.map((n) => ({
            target: n.target,
            summary: n.failureSummary,
          })),
        })),
      ).toEqual([]);
      await p.screenshot({
        path: `reports/screenshots/command-${mobile ? "mobile" : "desktop"}.png`,
        fullPage: true,
      });
      await p.keyboard.press("Escape");
      await expect(
        p.getByRole("button", { name: "Open command menu", exact: true }),
      ).toBeFocused();
      if (mobile) {
        await p
          .getByRole("button", { name: "Open navigation", exact: true })
          .click();
        await p
          .getByRole("navigation", { name: "Main navigation" })
          .getByRole("link", { name: "How it works", exact: true })
          .click();
        await expect(
          p.getByRole("button", { name: "Open navigation", exact: true }),
        ).toHaveAttribute("aria-expanded", "false");
      }
      await p.getByRole("button", { name: "Split", exact: true }).click();
      await p.getByLabel("After source").waitFor();
      expect(
        await p.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      await p.screenshot({
        path: `reports/screenshots/split-${mobile ? "mobile" : "desktop"}.png`,
        fullPage: true,
      });
      report.checks.push({
        mode: mobile ? "320px touch" : "1440px desktop",
        dialogAccessibility: "passed",
        dialogFocus: "passed",
        splitOverflow: "none",
      });
      report.policyViolations.push(...(await p.evaluate(() => window.__csp)));
      await c.close();
    }
    const ownerContext = await b.newContext({
      viewport: { width: 1440, height: 1000 },
      reducedMotion: "reduce",
    });
    const owner = await ownerContext.newPage();
    await owner.goto("http://127.0.0.1:8765/");
    await owner
      .getByRole("button", { name: "New repair", exact: true })
      .click();
    const formAudit = await new AxeBuilder({ page: owner })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(
      formAudit.violations.map((v) => ({
        id: v.id,
        nodes: v.nodes.map((n) => ({
          target: n.target,
          summary: n.failureSummary,
        })),
      })),
    ).toEqual([]);
    await owner.screenshot({
      path: "reports/screenshots/repair-form.png",
      fullPage: true,
    });
    await owner.keyboard.press("Escape");
    await expect(
      owner.getByRole("button", { name: "New repair", exact: true }),
    ).toBeFocused();
    await owner.close();
    report.checks.push({
      mode: "private repair form",
      accessibility: "passed",
      focusRestored: true,
    });
    expect(report.consoleErrors).toEqual([]);
    expect(report.policyViolations).toEqual([]);
    fs.writeFileSync(
      "reports/interaction-states.json",
      JSON.stringify(report, null, 2),
    );
    console.log(report);
  } finally {
    await b.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
