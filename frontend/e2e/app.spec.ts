import { test, expect, type Page } from "@playwright/test";

const source = { n: 1, bill: "HR 1165", number: "7.", heading: "Deletion rights", citation: "HR 1165 section 7",
  text: "[ADDED]The proposal would allow deletion requests.[/ADDED]", text_version: "Reported in House",
  versions: [{ section_id: "section-1", package_id: "BILLS-118hr1165rh", version_label: "Reported in House",
    source_url: "https://www.govinfo.gov/app/details/BILLS-118hr1165rh", rank: 1, score: 1 }] };

async function health(page: Page) {
  await page.route("**/api/health", route => route.fulfill({ json: {
    search: { status: "ok", sections: 408, methods: ["bm25", "semantic", "hybrid"], default_method: "hybrid", default_k: 5 },
    llm: { status: "ok", model: "qwen3:8b" }, checker: { status: "ok", model: "bespoke-minicheck" },
  } }));
}

test("answer, verification and citation navigation", async ({ page }) => {
  await health(page);
  const answer = "The proposal would allow deletion requests [1].";
  await page.route("**/api/answer", route => route.fulfill({ contentType: "application/x-ndjson", body: [
    { type: "sources", sources: [source] }, { type: "token", text: answer },
    { type: "done", answer, cited: [1], invalid: [] },
    { type: "support", sentences: [{ text: answer, citations: [1], verdict: "supported" }], supported: 1, total: 1 },
  ].map(e => JSON.stringify(e)).join("\n") + "\n" }));
  await page.goto("/");
  await page.getByRole("textbox", { name: "Question" }).fill("Can I ask for deletion?");
  await page.getByRole("button", { name: "Ask", exact: true }).click();
  await expect(page.getByText("1 of 1 sentences supported by their citations")).toBeVisible();
  await page.getByRole("link", { name: "Source 1, supported" }).click();
  await expect(page).toHaveURL(/#source-1$/);
  await page.locator("summary").first().click();
  await expect(page.locator("#source-1 ins")).toContainText("proposal would allow deletion");
  await expect(page.getByRole("link", { name: "Reported in House" })).toHaveAttribute("href", source.versions[0].source_url);
});

test("model errors leave the source passages available", async ({ page }) => {
  await health(page);
  await page.route("**/api/answer", route => route.fulfill({ contentType: "application/x-ndjson", body: [
    { type: "sources", sources: [source] }, { type: "error", stage: "llm", message: "Ollama is not running" },
  ].map(e => JSON.stringify(e)).join("\n") + "\n" }));
  await page.goto("/?q=deletion");
  await expect(page.getByText("The model couldn't answer")).toBeVisible();
  await expect(page.locator("#source-1")).toBeVisible();
});

test("saved answer evaluation displays all 30 questions", async ({ page }) => {
  await health(page);
  await page.goto("/evaluation");
  const section = page.getByRole("region", { name: "Answer grounding evaluation" });
  await expect(section.getByText("30 of 30 questions completed; 0 errors.", { exact: false })).toBeVisible();
  await expect(section.getByRole("table").locator("tbody tr")).toHaveCount(30);
  await expect(section).toContainText("not human accuracy");
});
