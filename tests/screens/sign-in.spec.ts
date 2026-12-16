// Phase 9: the sign-in screen (SCR-1 in docs/08, FR-1, NFR-2).

import { accounts, expect, expectNoSidewaysScrolling, holdBack, signIn, test } from "./website";

test("@phase9 a manager signs in and gets the calendar page with its menu", async ({
  page,
  website,
}) => {
  await page.goto(website.address);
  await expect(page.getByLabel("Email")).toBeVisible();
  await expectNoSidewaysScrolling(page);

  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await expect(page).toHaveURL(`${website.address}/calendar`);
  const menu = page.getByRole("navigation");
  await expect(menu.getByRole("link")).toHaveText(["Calendar"]);
  await expect(menu.getByRole("button")).toHaveText(["Sign out"]);
  await expectNoSidewaysScrolling(page);
});

test("@phase9 a wrong password shows a message and keeps the email", async ({ page, website }) => {
  await signIn(page, website, { ...accounts.manager, password: "wrong password" });
  await expect(page.getByRole("alert")).toHaveText("Wrong email or password");
  await expect(page.getByLabel("Email")).toHaveValue(accounts.manager.email);
  await expect(page.getByRole("button", { name: "Sign in" })).toBeEnabled();
  await expectNoSidewaysScrolling(page);
});

test("@phase9 the button is disabled while the system checks", async ({ page, website }) => {
  const answer = await holdBack(page, "**/api/session", "POST");
  await signIn(page, website);
  await expect(page.getByRole("button", { name: "Sign in" })).toBeDisabled();
  answer.release();
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
});

test("@phase9 without a connection the sign-in says that something went wrong", async ({
  page,
  website,
}) => {
  await page.goto(website.address);
  await expect(page.getByLabel("Email")).toBeVisible();
  await page.route("**/api/session", (route) => route.abort());
  await page.getByLabel("Email").fill(accounts.manager.email);
  await page.getByLabel("Password").fill(accounts.manager.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toContainText("Something went wrong. Try again");
  await expect(page.getByLabel("Email")).toHaveValue(accounts.manager.email);
});

test("@phase9 after a reload the user is still signed in", async ({ page, website }) => {
  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await expect(page).toHaveURL(`${website.address}/calendar`);
  await page.goto(website.address);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
});

test("@phase9 signing out returns to the sign-in", async ({ page, website }) => {
  await signIn(page, website);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Email")).toBeVisible();
  await page.goto(`${website.address}/calendar`);
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByRole("navigation")).toBeHidden();
});

test("@phase9 when signing out fails, the user is not told that it worked", async ({
  page,
  website,
}) => {
  // Otherwise the next person at a shared computer could open the calendar.
  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await page.route("**/api/session", (route) => route.abort());
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("alert")).toContainText("Something went wrong. Try again");
  await expect(page.getByLabel("Email")).toHaveCount(0);
  await page.unroute("**/api/session");
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Email")).toBeVisible();
});

test("@phase9 a server that fails at the start is not a missing session", async ({
  page,
  website,
}) => {
  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await page.route("**/api/session", (route) => route.abort());
  await page.reload();
  await expect(page.getByText("Something went wrong. Try again")).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveCount(0);
  await page.unroute("**/api/session");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
});

test("@phase9 an administrator sees that their part is not built yet", async ({
  page,
  website,
}) => {
  await signIn(page, website, accounts.administrator);
  await expect(page.getByText("This part is not built yet")).toBeVisible();
  await expect(page.getByRole("navigation").getByRole("link")).toHaveCount(0);
  await expectNoSidewaysScrolling(page);

  await page.goto(`${website.address}/calendar`);
  await expect(page.getByText("You are not allowed to see this page")).toBeVisible();
  await expect(page.getByLabel("Room type")).toHaveCount(0);
});

test("@phase9 an address that does not exist says so", async ({ page, website }) => {
  // The pages of FastAPI are switched off, so "/docs" is such an address (docs/10, "Rules").
  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  for (const path of ["/docs", "/calendar/unknown"]) {
    await page.goto(`${website.address}${path}`);
    await expect(page.getByText("This page does not exist")).toBeVisible();
    await expectNoSidewaysScrolling(page);
  }
});
