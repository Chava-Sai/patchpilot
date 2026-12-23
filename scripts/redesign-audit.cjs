const { chromium } = require("@playwright/test");
const AxeBuilder = require("@axe-core/playwright").default;
(async () => {
  const b = await chromium.launch();
  for (const width of [1440, 1024, 768, 390, 320]) {
    const c = await b.newContext({
      viewport: { width, height: 1000 },
      reducedMotion: "reduce",
    });
    const p = await c.newPage();
    await p.goto("http://127.0.0.1:8765/?preview");
    await p
      .getByRole("heading", {
        name: "A number mistaken for a docstring",
        exact: true,
      })
      .waitFor();
    const a = await new AxeBuilder({ page: p })
      .withTags(["wcag2a", "wcag2aa", "wcag21aa"])
      .analyze();
    console.log(
      width,
      JSON.stringify(
        a.violations.map((v) => ({
          id: v.id,
          nodes: v.nodes.map((n) => ({
            target: n.target,
            summary: n.failureSummary,
          })),
        })),
      ),
    );
    await c.close();
  }
  await b.close();
})();
