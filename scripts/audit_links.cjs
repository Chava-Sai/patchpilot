const { chromium, expect } = require("@playwright/test");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch();
  const base = process.env.PATCHPILOT_UI_URL || "http://127.0.0.1:8765";
  const report = { base, links: [], anchors: [], assets: [], errors: [] };
  const seen = new Set();
  try {
    const context = await browser.newContext();
    for (const path of [
      "/?preview",
      "/project-guide.html",
      "/project-status.html",
      "/testing-guide.html",
      "/research-report.html",
    ]) {
      const page = await context.newPage();
      page.on("pageerror", (e) => report.errors.push(e.message));
      page.on("response", (r) => {
        if (r.status() >= 400) report.errors.push(`${r.status()} ${r.url()}`);
      });
      await page.goto(base + path);
      if (path === "/?preview")
        await page.locator(".repair-heading h2").waitFor();
      await page.evaluate(() => document.fonts.ready);
      const links = await page
        .locator("a[href]")
        .evaluateAll((es) =>
          es.map((e) => ({
            href: e.getAttribute("href"),
            text: e.textContent.trim(),
          })),
        );
      for (const link of links) {
        const url = new URL(link.href, base + path);
        if (
          url.origin === base &&
          url.hash &&
          url.pathname === new URL(base + path).pathname
        ) {
          expect(
            await page
              .locator(`[id="${decodeURIComponent(url.hash.slice(1))}"]`)
              .count(),
          ).toBe(1);
          report.anchors.push({ from: path, target: url.hash, passed: true });
        }
        const address = url.origin + url.pathname + url.search;
        if (seen.has(address)) continue;
        seen.add(address);
        const response = await context.request.get(address, { timeout: 30000 });
        let verified=response.ok();
        const item={text:link.text,url:address,status:response.status()};
        // GitHub can rate-limit anonymous HTML checks while the file remains valid.
        // Verify the exact underlying public repository/file through its REST API.
        if (!verified && response.status()===429 && url.hostname==='github.com') {
          const parts=url.pathname.split('/').filter(Boolean);
          let endpoint='https://api.github.com/repos/'+parts.slice(0,2).map(encodeURIComponent).join('/');
          if(parts[2]==='blob' && parts.length>4) endpoint+='/contents/'+parts.slice(4).map(encodeURIComponent).join('/')+'?ref='+encodeURIComponent(parts[3]);
          const alternative=await context.request.get(endpoint,{headers:{'User-Agent':'PatchPilot-LinkAudit','Accept':'application/vnd.github+json'},timeout:30000});
          item.verificationMethod='GitHub REST resource; HTML temporarily rate-limited';
          item.verificationStatus=alternative.status();verified=alternative.ok();
        }
        report.links.push(item);
        expect(verified, `${address}: ${response.status()}`).toBe(true);
      }
      const images = await page
        .locator("img")
        .evaluateAll((es) =>
          es.map((e) => ({
            src: e.getAttribute("src"),
            loaded: e.complete && e.naturalWidth > 0,
          })),
        );
      report.assets.push(...images);
      for (const image of images) expect(image.loaded).toBe(true);
      await page.close();
    }
    expect(report.errors).toEqual([]);
    fs.writeFileSync(
      "reports/link-audit.json",
      JSON.stringify(report, null, 2),
    );
    console.log(
      `Verified ${report.links.length} unique destinations and ${report.anchors.length} on-page anchors.`,
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
