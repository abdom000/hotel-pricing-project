// Phase 10: the calendar (SCR-2 in docs/08, FR-12, NFR-1, NFR-2).

import type { Page } from "@playwright/test";
import {
  accounts,
  expect,
  expectNoSidewaysScrolling,
  holdBack,
  signIn,
  test,
  type Website,
} from "./website";

type Day = { date: string; level: string; price: number };
type RoomType = { id: number; name: string; base_price: number };

async function fromServer<Answer>(page: Page, website: Website, path: string): Promise<Answer> {
  const answer = await page.request.get(`${website.address}${path}`);
  expect(answer.status()).toBe(200);
  return (await answer.json()) as Answer;
}

// What a manager reads on the screen: one line per day, such as "2027-01-07 Medium 3,500".
async function daysOnScreen(page: Page): Promise<string[]> {
  return page.getByRole("listitem").evaluateAll((items) =>
    items.flatMap((item) => {
      const date = item.querySelector("time")?.dateTime;
      if (!date) return [];
      // biome-ignore lint/performance/useDomNodeTextContent: it would also read hidden text
      const text = (item as HTMLElement).innerText;
      const level = text.match(/Low|Medium|High/)?.[0];
      const price = text.match(/\d[\d,]{2,}/)?.[0];
      return [`${date} ${level} ${price}`];
    }),
  );
}

function asOnScreen(days: Day[]): string[] {
  return days.map(({ date, level, price }) => {
    const word = { low: "Low", medium: "Medium", high: "High" }[level];
    return `${date} ${word} ${price.toLocaleString("en-US")}`;
  });
}

test("@phase10 the calendar shows every day as the server calculated it", async ({
  page,
  website,
}) => {
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const roomTypes = await fromServer<RoomType[]>(page, website, "/api/room-types");
  const [first, second] = roomTypes;
  if (!first || !second) throw new Error("the sample data has fewer than two room types");
  const chooser = page.getByLabel("Room type");
  await expect(chooser.getByRole("option")).toHaveText(roomTypes.map(({ name }) => name));
  await expect(chooser).toHaveValue(String(first.id));

  const days = await fromServer<Day[]>(page, website, `/api/room-types/${first.id}/calendar`);
  expect(new Set(days.map(({ level }) => level))).toEqual(new Set(["low", "medium", "high"]));
  expect(await daysOnScreen(page)).toEqual(asOnScreen(days));
  await expectNoSidewaysScrolling(page);

  // Another room type, also after a reload.
  await chooser.selectOption(second.name);
  const others = await fromServer<Day[]>(page, website, `/api/room-types/${second.id}/calendar`);
  expect(asOnScreen(others)).not.toEqual(asOnScreen(days));
  await expect.poll(() => daysOnScreen(page)).toEqual(asOnScreen(others));
  await page.reload();
  await expect(chooser).toHaveValue(String(second.id));
  await expect.poll(() => daysOnScreen(page)).toEqual(asOnScreen(others));
});

test("@phase10 a hotel without room types sees the empty state", async ({ page, website }) => {
  await signIn(page, website, accounts.managerWithoutRooms);
  await expect(page.getByText("No room types yet")).toBeVisible();
  await expect(page.getByLabel("Room type")).toHaveCount(0);
  await expect(page.locator("time")).toHaveCount(0);
  await expect(page.getByRole("main").getByRole("link")).toHaveCount(0);
  await expectNoSidewaysScrolling(page);
});

test("@phase10 an empty grid is shown while something loads", async ({ page, website }) => {
  async function expectEmptyGrid() {
    await expect(page.getByRole("status")).toHaveText("Loading the calendar");
    await expect(page.locator("[aria-busy=true]")).toBeVisible();
    await expect(page.locator("time")).toHaveCount(0);
    await expect(page.getByText("No room types yet")).toHaveCount(0);
    await expectNoSidewaysScrolling(page);
  }

  const roomTypes = await holdBack(page, "**/api/room-types");
  const first = await holdBack(page, "**/api/room-types/*/calendar");
  await signIn(page, website);
  await expectEmptyGrid();
  roomTypes.release();
  await expect(page.getByLabel("Room type")).toBeVisible();
  await expectEmptyGrid();
  first.release();
  await expect(page.locator("time")).toHaveCount(365);
  await expect(page.getByText("Loading the calendar")).toHaveCount(0);

  // The prices of the last room type disappear at once, not only when the new ones arrive.
  const second = await holdBack(page, "**/api/room-types/*/calendar");
  await page.getByLabel("Room type").selectOption({ index: 1 });
  await expectEmptyGrid();
  second.release();
  await expect(page.locator("time")).toHaveCount(365);
});

test("@phase10 a stopped server leads to the error state and back", async ({ page, website }) => {
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  await website.stop();
  try {
    await page.getByLabel("Room type").selectOption({ index: 1 });
    await expect(page.getByRole("alert")).toContainText("The calendar could not be loaded");
    await expect(page.locator("time")).toHaveCount(0);
    await expectNoSidewaysScrolling(page);
  } finally {
    await website.start();
  }
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("time")).toHaveCount(365);
  await expect(page.getByRole("alert")).toHaveCount(0);
});

test("@phase10 'Try again' also loads the room types again", async ({ page, website }) => {
  await page.route("**/api/room-types", (route) => route.abort());
  await signIn(page, website);
  await expect(page.getByRole("alert")).toContainText("The calendar could not be loaded");
  await expect(page.getByText("No room types yet")).toHaveCount(0);
  await page.unroute("**/api/room-types");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("time")).toHaveCount(365);
});

test("@phase10 a late answer never replaces the newer one", async ({ page, website }) => {
  // Otherwise the manager reads the prices of one room type under the name of another.
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const roomTypes = await fromServer<RoomType[]>(page, website, "/api/room-types");
  const [first, second, third] = roomTypes;
  if (!first || !second || !third) throw new Error("the sample data needs three room types");
  const late = await holdBack(page, `**/api/room-types/${second.id}/calendar`);
  const chooser = page.getByLabel("Room type");
  await chooser.selectOption(second.name);
  await chooser.selectOption(third.name);
  const days = await fromServer<Day[]>(page, website, `/api/room-types/${third.id}/calendar`);
  await expect.poll(() => daysOnScreen(page)).toEqual(asOnScreen(days));
  const lateAnswer = page.waitForResponse(`**/api/room-types/${second.id}/calendar`);
  late.release();
  await (await lateAnswer).finished();
  await page.evaluate(() => new Promise((done) => setTimeout(done, 100)));
  await expect(chooser).toHaveValue(String(third.id));
  expect(await daysOnScreen(page)).toEqual(asOnScreen(days));
});

test("@phase10 when the session has ended, the sign-in screen opens", async ({ page, website }) => {
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  await page.context().clearCookies();
  await page.getByLabel("Room type").selectOption({ index: 1 });
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.locator("time")).toHaveCount(0);
});

test("@phase10 the highest price and the longest name are not cut off", async ({
  page,
  largeWebsite,
}) => {
  // docs/11, "Limits": up to 1,000,000 roubles and 60 characters.
  await signIn(page, largeWebsite);
  const chooser = page.getByLabel("Room type");
  await expect(chooser.getByRole("option")).toHaveCount(10);
  const roomTypes = await fromServer<RoomType[]>(page, largeWebsite, "/api/room-types");
  const expensive = roomTypes.find(({ base_price }) => base_price === 1_000_000);
  if (!expensive) throw new Error("the large sample data has no price of 1,000,000");
  await chooser.selectOption(String(expensive.id));
  await expect(page.locator("li", { hasText: "1,000,000" })).toHaveCount(365);
  const cutOff = await page.getByRole("listitem").evaluateAll((items) =>
    items
      .flatMap((item) => [item, ...item.querySelectorAll("*")])
      .filter(({ clientWidth, scrollWidth }) => clientWidth > 0 && scrollWidth > clientWidth)
      .map(({ tagName, textContent }) => `${tagName} ${textContent}`),
  );
  expect(cutOff).toEqual([]);
  await expectNoSidewaysScrolling(page);

  await chooser.selectOption({ label: roomTypes.find(({ name }) => name.length === 60)?.name });
  await expect(page.locator("time")).toHaveCount(365);
  await expectNoSidewaysScrolling(page);
});

test("@phase10 NFR-1 the calendar is shown in under 2 seconds", async ({ page, largeWebsite }) => {
  // "With 10 room types in the hotel and 300 confirmed events, the 12-month calendar for one room
  // type is shown in under 2 seconds."
  await signIn(page, largeWebsite);
  await expect(page.getByLabel("Room type").getByRole("option")).toHaveCount(10);
  await page.goto(`${largeWebsite.address}/calendar`);
  const shown = await page.waitForFunction(() =>
    document.querySelectorAll("time").length === 365 ? performance.now() : 0,
  );
  expect(await shown.jsonValue()).toBeLessThan(2000);
});
