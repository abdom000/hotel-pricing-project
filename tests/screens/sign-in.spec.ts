// Phase 9: the sign-in screen (SCR-1 in docs/08, FR-1, NFR-2).

import type { Page } from "@playwright/test";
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

test("@phase9 a wrong value is named next to its field, and the typed values stay", async ({
  page,
  website,
}) => {
  // docs/10, "Errors": "A message that names the field. The typed values stay".
  await page.goto(website.address);
  const [email, password] = [page.getByLabel("Email"), page.getByLabel("Password")];
  const button = page.getByRole("button", { name: "Sign in" });
  await button.click();
  await expect(email).toHaveAccessibleDescription("Fill in this field");
  await expect(password).toHaveAccessibleDescription("Fill in this field");
  await expect(email).toBeFocused();
  await expectNoSidewaysScrolling(page);

  await email.fill(accounts.manager.email);
  await password.fill("x".repeat(129));
  await button.click();
  await expect(password).toHaveAccessibleDescription("This text is too long");
  await expect(email).toHaveAccessibleDescription("");
  await expect(email).toHaveValue(accounts.manager.email);
  await expect(password).toBeFocused();

  // Only the server decides what is wrong. A browser would refuse this text in its own language.
  await email.fill("not an address");
  await password.fill("wrong password");
  await button.click();
  await expect(page.getByRole("alert")).toHaveText("Wrong email or password");
});

test("@phase9 a failure of the server is shown with its request id", async ({ page, website }) => {
  // docs/10, "Errors": with the id, the developer finds the failure in the log.
  await page.goto(website.address);
  await expect(page.getByLabel("Email")).toBeVisible();
  const refusal = {
    code: "unavailable",
    message: "Something went wrong. Try again",
    request_id: "0123456789ab",
    fields: [],
  };
  await page.route("**/api/session", (route) => route.fulfill({ status: 503, json: refusal }));
  await signInWithoutOpeningThePage(page);
  await expect(page.getByRole("alert")).toContainText("Something went wrong. Try again");
  await expect(page.getByRole("alert")).toContainText("0123456789ab");

  await page.reload();
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
  await expect(page.getByRole("alert")).toContainText("0123456789ab");
});

test("@phase9 an error page of the host is not shown as a refusal", async ({ page, website }) => {
  await page.goto(website.address);
  await expect(page.getByLabel("Email")).toBeVisible();
  for (const answer of [{ body: "<h1>Bad gateway</h1>" }, { json: { error: "bad gateway" } }]) {
    await page.route("**/api/session", (route) => route.fulfill({ status: 502, ...answer }));
    await signInWithoutOpeningThePage(page);
    await expect(page.getByRole("alert")).toHaveText("Something went wrong. Try again");
    await page.unroute("**/api/session");
  }
});

test("@phase9 every role gets its own first screen, wherever it signs in", async ({
  page,
  website,
}) => {
  // docs/07: the sign-in leads to the calendar or to the part of the administrator.
  await page.goto(`${website.address}/calendar`);
  await signInWithoutOpeningThePage(page, accounts.administrator);
  await expect(page.getByText("This part is not built yet")).toBeVisible();
  await expect(page).toHaveURL(`${website.address}/`);
  await page.getByRole("button", { name: "Sign out" }).click();

  await page.goto(`${website.address}/no/such/page`);
  await signInWithoutOpeningThePage(page);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await expect(page).toHaveURL(`${website.address}/calendar`);

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page).toHaveURL(`${website.address}/`);
});

test("@phase9 the sign-in does not flash up while the server is asked", async ({
  page,
  website,
}) => {
  await signIn(page, website);
  await expect(page.getByRole("navigation")).toBeVisible();
  const answer = await holdBack(page, "**/api/session");
  await page.reload();
  await expect(page.locator("[aria-busy=true]")).toBeVisible();
  await expect(page.getByLabel("Email")).toHaveCount(0);
  answer.release();
  await expect(page.getByRole("navigation")).toBeVisible();
});

test("@phase9 'Try again' asks once more who is signed in", async ({ page, website }) => {
  await signIn(page, website);
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
  await page.route("**/api/session", (route) => route.abort());
  await page.reload();
  const again = page.getByRole("button", { name: "Try again" });
  await again.click();
  await expect(page.getByText("Something went wrong. Try again")).toBeVisible();
  await page.unroute("**/api/session");
  const answer = await holdBack(page, "**/api/session");
  await again.click();
  await expect(page.getByRole("alert")).toHaveCount(0);
  answer.release();
  await expect(page.getByRole("heading", { name: "Calendar" })).toBeVisible();
});

test("@phase9 the button Back does not bring back the screens after signing out", async ({
  page,
  website,
  context,
}) => {
  // Browsers can keep a whole page in memory and show it again exactly as it was. They tell the page
  // about it with this event. The browsers of the tests never do it by themselves.
  await signIn(page, website);
  await expect(page.getByRole("navigation")).toBeVisible();
  const other = await context.newPage();
  await other.goto(website.address);
  await other.getByRole("button", { name: "Sign out" }).click();
  await expect(other.getByLabel("Email")).toBeVisible();

  await page.evaluate(() => {
    dispatchEvent(new PageTransitionEvent("pageshow", { persisted: true }));
  });
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByRole("navigation")).toHaveCount(0);
});

async function signInWithoutOpeningThePage(
  page: Page,
  account: { email: string; password: string } = accounts.manager,
): Promise<void> {
  await page.getByLabel("Email").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
}
