const { test, expect } = require("@playwright/test");
const fs = require("node:fs");
const AxeBuilder = require("@axe-core/playwright").default;
const studies = require("../../frontend/src/studies.json");
const openRun = (page, id) => page.goto("/?preview&run=" + id + "#workbench");
const result = (page) => page.locator(".result-status");

test("each published patch, exact source lines, counts and test failures match the archive", async ({
  page,
}) => {
  const writes = [];
  page.on("request", (r) => {
    if (r.method() !== "GET") writes.push(r.url());
  });
  await page.goto("/?preview");
  await expect(page.locator(".run-item")).toHaveCount(15);
  for (const row of studies) {
    await page.locator(".run-item").filter({ hasText: row.title }).click();
    await expect(page.locator(".repair-heading h2")).toHaveText(row.title);
    const path = "reports/" + row.study.folder + "/";
    const patch = fs.readFileSync(path + row.id + ".patch", "utf8");
    await expect(page.locator(".file-bar code")).toHaveText(row.source_file);
    const items = patch
      .split("\n")
      .filter((l) => /^[ +-]/.test(l) && !/^---|^\+\+\+/.test(l));
    expect(await page.locator(".code-line code").allTextContents()).toEqual(
      items.map((l) => l.slice(1) + "\n"),
    );
    await page.getByRole("button", { name: "Split", exact: true }).click();
    for (const [name, skip] of [
      ["Before", "+"],
      ["After", "-"],
    ]) {
      expect(
        await page
          .getByLabel(name + " source")
          .locator("code")
          .allTextContents(),
      ).toEqual(
        items.filter((l) => l[0] !== skip).map((l) => l.slice(1) + "\n"),
      );
    }
    await page.getByRole("tab", { name: /Test evidence/ }).click();
    const model = JSON.parse(
      fs.readFileSync(path + "official-reports/model/" + row.id + ".json"),
    )[row.id];
    const tests = model.tests_status.FAIL_TO_PASS;
    const issue = page
      .locator("details.test-row")
      .filter({ hasText: "Candidate · issue tests" });
    await issue.locator("summary").click();
    for (const name of [...tests.failure, ...tests.success])
      await expect(issue.locator("pre")).toContainText(name);
    await page.getByRole("tab", { name: "Run details" }).click();
    await expect(page.locator(".study-trace")).toContainText(row.study.base);
    await expect(page.locator(".study-trace")).toContainText(
      model.resolved ? "Resolved" : "Unresolved",
    );
    await expect(
      page.getByRole("button", { name: "Accept patch" }),
    ).toHaveCount(0);
  }
  expect(writes).toEqual([]);
});

test("geometry distinguishes the official pass, regression, and separate follow-up", async ({
  page,
}) => {
  await openRun(page, "sympy__sympy-22714");
  await expect(result(page)).toHaveText("Regression found");
  await expect(page.locator(".check-overview")).toContainText(
    "11/11 preserved",
  );
  await page
    .getByRole("button", { name: "Assistant revision", exact: true })
    .click();
  await expect(page.locator(".added")).toContainText("is_extended_real");
  await expect(page.locator(".check-overview")).toContainText(
    "26 extra checks",
  );
  await expect(page.locator(".phase-summary")).toContainText(
    "does not change the frozen model score",
  );
  await page.getByRole("tab", { name: /Test evidence/ }).click();
  const extra = page.locator(".test-row").last();
  await extra.locator("summary").click();
  await expect(extra).toContainText("permits an imaginary coordinate");
  const link = page.url();
  await page.reload();
  await expect(result(page)).toHaveText("Regression found");
  await expect(page.locator(".added")).toContainText("if evaluate and");
  await expect(page).toHaveURL(link);
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download evidence" }).click();
  const record = JSON.parse(
    fs.readFileSync(await (await download).path(), "utf8"),
  );
  expect(record.study.resolved).toBe(true);
  expect(record.study.extra.passed).toBe(false);
  expect(record.study.revision.probes).toBe(26);
});

for (const width of [320, 390, 1440]) {
  test(`share the displayed correction and return to model evidence at ${width}px`, async ({
    page,
    context,
  }) => {
    await context.grantPermissions(["clipboard-write", "clipboard-read"]);
    await page.setViewportSize({ width, height: 900 });
    await openRun(page, "sympy__sympy-22714");
    await page.getByRole("button", { name: "Assistant revision" }).click();
    await page.getByRole("button", { name: "Copy repair link" }).click();
    const url = await page.evaluate(() => navigator.clipboard.readText());
    expect(new URL(url).searchParams.get("revision")).toBe("assistant");
    await page.goto(url);
    await page.reload();
    await expect(result(page)).toHaveText("Assistant revision");
    await expect(page.locator(".check-overview")).toContainText(
      "26 extra checks",
    );
    await page.getByRole("button", { name: "Copy revision" }).click();
    expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(
      studies.find((r) => r.id === "sympy__sympy-22714").study.revision.patch,
    );
    await page.getByRole("button", { name: "Model patch" }).click();
    await expect(page).not.toHaveURL(/revision=/);
    await expect(result(page)).toHaveText("Regression found");
    await page.goto(
      "/?run=pytest-dev__pytest-11143&revision=assistant#workbench",
    );
    await expect(result(page)).toHaveText("Checks passed");
    await expect(page).not.toHaveURL(/revision=/);
  });
}

test("pre-existing failures and missing coverage remain explicit", async ({
  page,
}) => {
  await openRun(page, "pytest-dev__pytest-11148");
  await expect(page.locator(".check-overview")).toContainText(
    "128/128 preserved",
  );
  await page.getByRole("tab", { name: /Test evidence/ }).click();
  await expect(page.locator(".checks-panel")).toContainText(
    "excluded from new regressions",
  );
  await openRun(page, "sympy__sympy-24102");
  await expect(page.locator(".check-overview")).toContainText(
    "No regression coverage",
  );
  await openRun(page, "sympy__sympy-20442");
  await expect(page.locator(".check-overview")).toContainText(
    "18/24 preserved",
  );
  await expect(result(page)).toHaveText("Regression found");
});

test("narrow phone can switch between research and practice, share and recover links", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-write", "clipboard-read"]);
  await page.setViewportSize({ width: 320, height: 760 });
  await openRun(page, "unknown");
  await expect(page.getByRole("status")).toContainText("unavailable");
  for (const [key, phrase] of [
    ["22714", "Real points"],
    ["monomials.py", "Missing terms"],
    ["chunk-tail", "Chunking"],
  ]) {
    await page.getByRole("button", { name: "Choose a repair" }).click();
    await page.getByRole("searchbox").fill(key);
    await page
      .getByRole("dialog")
      .getByRole("button", { name: new RegExp(phrase) })
      .click();
    await expect(page.locator(".repair-heading h2")).toContainText(phrase);
    await page.getByRole("button", { name: "Copy repair link" }).click();
    const link = await page.evaluate(() => navigator.clipboard.readText());
    expect(link).toBe(page.url());
    await page.goto(link);
    await page.reload();
    await expect(page.locator(".repair-heading h2")).toContainText(phrase);
    await page.getByRole("button", { name: "Split", exact: true }).click();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBe(true);
  }
});

test("shared URLs carry only the selected recording", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/?run=sympy__sympy-22714&unrelated=private#workbench");
  await expect(page.locator(".repair-heading h2")).toContainText("Real points");
  await page.getByRole("button", { name: "Copy repair link" }).click();
  const link = new URL(
    await page.evaluate(() => navigator.clipboard.readText()),
  );
  expect(link.searchParams.has("unrelated")).toBe(false);
  expect(link.searchParams.get("run")).toBe("sympy__sympy-22714");
  expect(link.hash).toBe("#workbench");
});
test("public guides stay readable at both extremes", async ({ page }) => {
  for (const width of [320, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const slug of [
      "project-guide",
      "project-status",
      "testing-guide",
      "research-report",
    ]) {
      await page.goto("/" + slug + ".html");
      await expect(page.locator("h1")).toBeVisible();
      await page.evaluate(() => document.fonts.ready);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      ).toBe(true);
      const result = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
        .analyze();
      expect(result.violations.map((v) => v.id)).toEqual([]);
    }
  }
});
