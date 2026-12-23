const { test, expect } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
const fs = require("node:fs");
const evidence = JSON.parse(
  fs.readFileSync("frontend/public/evidence.json", "utf8"),
);
async function openPreview(page, practice = false) {
  await page.goto(
    practice ? "/?preview&run=" + evidence.runs[0].id : "/?preview",
  );
  await expect(
    page.getByRole("heading", {
      name: practice
        ? "Empty averages silently return zero"
        : "A number mistaken for a docstring",
      exact: true,
    }),
  ).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
}
async function startDemo(page, strategy = "fixed") {
  await page.getByRole("button", { name: "New repair", exact: true }).click();
  await page.getByLabel("Repair method").selectOption(strategy);
  const response = page.waitForResponse(
    (r) => r.url().endsWith("/api/attempt") && r.status() === 202,
  );
  await page
    .getByRole("button", { name: "Run scripted demo", exact: true })
    .click();
  const { id } = await (await response).json();
  await expect(page.locator(".result-status")).toContainText(
    strategy === "fixed" ? "Checks passed" : "Regression found",
  );
  return id;
}
test("local repairs preserve review and regression boundaries", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await startDemo(page);
  await page.getByRole("button", { name: "Accept patch", exact: true }).click();
  await expect(page.locator(".phase-summary")).toContainText(
    "Accepted locally. No code was merged.",
  );
  await page
    .getByRole("button", { name: "Request changes", exact: true })
    .click();
  await expect(page.locator(".phase-summary")).toContainText(
    "Changes requested. No code was merged.",
  );
  await startDemo(page, "regression");
  await page.getByRole("button", { name: /Review/ }).click();
  await expect(page.locator(".phase-summary")).toContainText(
    "not ready for approval",
  );
  await expect(
    page.getByRole("button", { name: "Accept patch", exact: true }),
  ).toHaveCount(0);
  expect(errors).toEqual([]);
});
test("public evidence: keyboard tabs, comparisons, search and export", async ({
  page,
}) => {
  await openPreview(page, true);
  await expect(
    page.getByRole("button", { name: "New repair", exact: true }),
  ).toHaveCount(0);
  await expect(page.getByText("Removed line: ", { exact: true })).toHaveCount(
    1,
  );
  await page.getByRole("button", { name: "Split", exact: true }).click();
  await expect(page.getByLabel("Before source")).toContainText(
    "if values else 0",
  );
  await expect(page.getByLabel("After source")).toContainText("ValueError");
  await page
    .getByRole("tab", { name: "Code change", exact: true })
    .press("ArrowRight");
  await expect(
    page.getByRole("tab", { name: /Test evidence/ }),
  ).toHaveAttribute("aria-selected", "true");
  await page.locator(".test-row summary").first().click();
  await expect(page.locator(".test-row").first()).toContainText(
    "AssertionError",
  );
  await page.getByRole("tab", { name: /Test evidence/ }).press("End");
  await expect(page.locator(".trace-id")).toContainText(
    evidence.runs[0].trace_id,
  );
  await page.keyboard.press("Control+k");
  await page
    .getByRole("searchbox", { name: "Find an issue" })
    .fill("no-such-repair");
  await expect(
    page.getByText("No matching repairs.", { exact: false }),
  ).toBeVisible();
  await page.getByRole("searchbox", { name: "Find an issue" }).fill("chunk");
  await page
    .getByRole("dialog")
    .getByRole("button", { name: /Chunking/ })
    .click();
  await expect(page.locator(".repair-heading h2")).toContainText("Chunking");
  await expect(page.locator("#workbench-title")).toBeFocused();
  const finder = page.getByRole("button", {
    name: "Find another repair",
    exact: true,
  });
  await finder.click();
  await page.keyboard.press("Escape");
  await expect(finder).toBeFocused();
  const exported = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Download evidence", exact: true })
    .click();
  const download = await exported;
  expect(download.suggestedFilename()).toMatch(/^patchpilot-.*\.json$/);
  const contents = JSON.parse(fs.readFileSync(await download.path(), "utf8"));
  expect(contents.case_id).toBe("chunk-tail");
});
test("recorded replay pauses, resumes, restarts and never launches a repair", async ({
  page,
}) => {
  const mutations = [];
  page.on("request", (r) => {
    if (r.method() === "POST") mutations.push(r.url());
  });
  await openPreview(page);
  await page
    .getByRole("button", { name: "Replay repair", exact: true })
    .first()
    .click();
  await expect(
    page.getByRole("button", { name: "Pause replay", exact: true }),
  ).toBeVisible();
  await page.waitForTimeout(650);
  await page.getByRole("button", { name: "Pause replay", exact: true }).click();
  const before = await page.locator(".replay-track span").getAttribute("style");
  await page.waitForTimeout(250);
  expect(await page.locator(".replay-track span").getAttribute("style")).toBe(
    before,
  );
  await page
    .getByRole("button", { name: "Resume replay", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Replay repair", exact: true }),
  ).toBeVisible({ timeout: 6000 });
  await expect(page.getByRole("button", { name: /Review/ })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.getByRole("button", { name: "Reset replay", exact: true }).click();
  await expect(page.getByLabel("Original source")).toBeVisible();
  expect(mutations).toEqual([]);
});
test("load failure can be retried", async ({ page }) => {
  await page.route("**/evidence.json", (r) =>
    r.fulfill({
      status: 503,
      contentType: "application/json",
      body: JSON.stringify({ error: "Evidence temporarily unavailable" }),
    }),
  );
  await page.goto("/?preview");
  await expect(
    page.getByRole("heading", { name: "Evidence couldn’t load." }),
  ).toBeVisible();
  await page.unroute("**/evidence.json");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator(".repair-heading h2")).toContainText(
    "A number mistaken",
  );
});
for (const width of [1440, 1024, 768, 390, 320])
  test(`responsive layout and accessibility at ${width}px`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await openPreview(page);
    await page.evaluate(() => document.fonts.ready);
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
    const audit = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    expect(
      audit.violations.map((v) => ({
        id: v.id,
        nodes: v.nodes.map((n) => n.target),
      })),
    ).toEqual([]);
    await page.screenshot({
      path: `reports/screenshots/redesign-${width}.png`,
      fullPage: true,
    });
  });

test("mobile navigation opens into its links and Escape restores focus", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await openPreview(page);
  const opener = page.getByRole("button", {
    name: "Open navigation",
    exact: true,
  });
  await opener.click();
  await expect(
    page
      .getByRole("navigation", { name: "Main navigation" })
      .getByRole("link", { name: "Workbench", exact: true }),
  ).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(opener).toHaveAttribute("aria-expanded", "false");
  await expect(opener).toBeFocused();
});
test("an empty workspace and unavailable model provide a clear recovery path", async ({
  page,
}) => {
  await page.route("**/api/state", (r) =>
    r.fulfill({
      json: { runs: [], cases: evidence.cases, token: "test-only" },
    }),
  );
  await page.route("**/api/runtime", (r) =>
    r.fulfill({
      json: {
        ollama: false,
        docker: false,
        kubernetes: false,
        models: [],
        repositories: [],
        github_auth: "unavailable",
      },
    }),
  );
  const attempts = [];
  page.on("request", (r) => {
    if (r.url().endsWith("/api/attempt")) attempts.push(r.url());
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "No repairs yet.", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "New repair", exact: true }).click();
  await page
    .getByRole("button", { name: "Run AI repair", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("runtime is unavailable");
  expect(attempts).toEqual([]);
});
test("long issue content reflows at 320px without hiding controls", async ({
  page,
}) => {
  const copy = structuredClone(evidence);
  copy.runs[0].title =
    "Issue: " + "long-unbroken-reproduction-title".repeat(12);
  await page.route("**/evidence.json", (r) => r.fulfill({ json: copy }));
  await page.setViewportSize({ width: 320, height: 900 });
  await page.goto("/?preview&run=" + copy.runs[0].id);
  await expect(page.locator(".repair-heading h2")).toContainText(
    "long-unbroken",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
  await page.getByRole("tab", { name: /Test evidence/ }).click();
  await expect(page.locator("#panel-checks")).toBeVisible();
});
