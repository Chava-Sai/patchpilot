const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testDir: './tests/browser',
  workers: 1,
  timeout: 30000,
  use: { baseURL: 'http://127.0.0.1:8766', trace: 'retain-on-failure' },
  webServer: {
    command: 'PATCHPILOT_DB=.patchpilot/browser-tests.sqlite3 python3 -m patchpilot serve --port 8766',
    url: 'http://127.0.0.1:8766',
    reuseExistingServer: false
  }
});
