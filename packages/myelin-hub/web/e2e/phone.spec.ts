import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));

/**
 * The phone's screens (ADR-0019). Who may come in and what is served is tested in
 * test_phone_door.py; here the Hub's own answers are marked as the door marks them, and every
 * write the page might try fails the test. Runs after hub*.spec.ts, on the Vault they made.
 */
test("폰: 찾기 → 노트 읽기, 쓰기 단추 없음, 가로 넘침 없음", async ({ browser }) => {
  expect(readFileSync(path.join(__dirname, ".e2e-state.json"), "utf-8")).toContain("vault");
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
  const writes: string[] = [];
  page.on("request", (r) => { if (r.method() !== "GET") writes.push(`${r.method()} ${r.url()}`); });
  await page.route("**/api/vault", async (route) => {
    const res = await route.fetch();
    await route.fulfill({ response: res, json: { ...(await res.json()), mode: "phone", root: "" } });
  });
  await page.goto("/");
  await expect(page.getByTestId("find-input")).toBeVisible();
  await expect(page.getByTestId("nav-settings")).toHaveCount(0);
  await page.getByTestId("find-input").fill("MYELIN");
  await page.getByTestId("find-input").press("Enter");
  await page.getByTestId("find-results").getByTestId("note-link").first().click();
  await expect(page.getByTestId("note-body")).not.toBeEmpty();
  await page.goBack();
  await expect(page.getByTestId("find-input")).toHaveValue("MYELIN");
  for (const to of ["/", "/dashboard", "/domains", "/review", "/settings"]) {
    await page.goto(to);
    await expect(page.locator("h1")).toBeVisible();
    const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(over, `${to} 가로 넘침`).toBeLessThanOrEqual(0);
    await expect(page.locator('a[href^="obsidian:"]')).toHaveCount(0);
    for (const id of ["promote", "reject", "patch-apply", "commons-publish"]) await expect(page.getByTestId(id)).toHaveCount(0);
  }
  expect(writes).toEqual([]);
  await page.close();
});
