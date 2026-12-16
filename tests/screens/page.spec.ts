// Phase 8: the server delivers the screens (docs/09, "Two applications"; NFR-2).

import { expect, expectNoSidewaysScrolling, test } from "./website";

test("@phase8 the page opens at every address, also after a reload", async ({ page, website }) => {
  const heading = page.getByRole("heading", { name: "Hotel pricing" });
  for (const path of ["/", "/calendar"]) {
    await page.goto(`${website.address}${path}`);
    await expect(heading).toBeVisible();
    await page.reload();
    await expect(heading).toBeVisible();
    await expectNoSidewaysScrolling(page);
  }
});

test("@phase8 an unknown address of the server is refused, not answered with the page", async ({
  page,
  website,
}) => {
  const answer = await page.request.get(`${website.address}/api/unknown`);
  expect(answer.status()).toBe(404);
  expect(await answer.json()).toMatchObject({ code: "not_found" });
});

test("@phase8 no browser keeps an old page after a deployment", async ({ page, website }) => {
  // The page names the files with the code, and their names change with every build. So a browser
  // that asks for the page again always gets the new code.
  const answer = await page.goto(`${website.address}/calendar`);
  expect(answer?.headers()["cache-control"]).toBe("no-cache");
});
