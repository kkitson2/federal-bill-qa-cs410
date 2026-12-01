import { test, expect } from "@playwright/test";

test.describe("real local models and database", () => {
  test.skip(process.env.BILLBRIDGE_LIVE !== "1", "Opt in with the real answer service running");
  for (const question of ["Can I make my bank delete the personal information it has about me?", "Would TikTok be banned in the United States?"]) {
    test(question, async ({ page }, testInfo) => {
      test.setTimeout(300_000);
      const errors: string[] = [];
      page.on("pageerror", e => errors.push(e.message));
      await page.goto("/");
      await page.getByRole("combobox").waitFor();
      await page.getByRole("textbox", { name: "Question" }).fill(question);
      const response = page.waitForResponse(r => r.url().endsWith("/api/answer"));
      await page.getByRole("button", { name: "Ask", exact: true }).click();
      const result = await response;
      expect(result.status()).toBe(200);
      const events = (await result.text()).trim().split("\n").map(line => JSON.parse(line));
      await testInfo.attach("answer-events", { body: JSON.stringify(events, null, 2), contentType: "application/json" });
      expect(events.some(e => e.type === "error")).toBe(false);
      expect(events.some(e => e.type === "support")).toBe(true);
      expect(events.find(e => e.type === "done").invalid).toEqual([]);
      await expect(page.getByText(/sentences supported by their citations/)).toBeVisible();
      await page.locator('a[href^="#source-"]').first().click();
      await expect(page).toHaveURL(/#source-\d+$/);
      await page.locator("summary").first().click();
      expect(errors).toEqual([]);
      await page.screenshot({ path: testInfo.outputPath("answer.png"), fullPage: true });
    });
  }
});
