const { chromium } = require("@playwright/test");
(async () => {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  try {
    for (const width of [1366, 390]) {
      const page = await browser.newPage({ viewport: { width, height: 840 } });
      page.setDefaultTimeout(8000);
      page.on("pageerror", console.error);
      await page.route("**/api/chats", (route) =>
        route.fulfill({
          json:
            route.request().method() === "POST"
              ? { id: "test", title: "New chat", messages: [] }
              : [],
        }),
      );
      await page.route("**/api/chat", (route) =>
        route.fulfill({
          contentType: "application/x-ndjson",
          body: '{"delta":"**Welcome back**"}\n{"done":true,"title":"Welcome"}\n',
        }),
      );
      await page.goto("http://127.0.0.1:8000");
      await page.getByText("Build a Python API").click();
      if (await page.evaluate(() => document.body.scrollWidth > innerWidth))
        throw Error("overflow");
      await page.getByTitle("Send message").click();
      await page.locator("strong").waitFor();
      await page.getByTitle("Regenerate response").click();
      await page.getByTitle("Model settings").click();
      await page.getByText("Done", { exact: true }).click();
      console.log("Passed", width);
    }
  } finally {
    await browser.close();
  }
})();

