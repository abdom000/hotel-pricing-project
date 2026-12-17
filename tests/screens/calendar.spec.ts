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

for (const timezoneId of ["Pacific/Honolulu", "Pacific/Kiritimati"]) {
  test.describe(() => {
    test.use({ timezoneId });

    test(`@phase10 every day stands in its month and under its weekday, seen from ${timezoneId}`, async ({
      page,
      website,
    }) => {
      // These are dates in Kazan (docs/06, "Entities"), also when the manager travels.
      await signIn(page, website);
      await expect(page.locator("time")).toHaveCount(365);
      const [first] = await fromServer<RoomType[]>(page, website, "/api/room-types");
      const days = await fromServer<Day[]>(page, website, `/api/room-types/${first?.id}/calendar`);
      const names = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
      const places = await page.locator("time").evaluateAll((times, names) => {
        const left = (element: Element) => Math.round(element.getBoundingClientRect().left);
        return times.map((time) => {
          const month = time.closest("section");
          const cell = time.closest("li");
          if (!month || !cell) return "outside of a month";
          const weekday = [...month.querySelectorAll("*")].find(
            (element) => names.includes(element.innerHTML) && left(element) === left(cell),
          );
          const heading = month.querySelector("h2")?.textContent;
          return `${weekday?.textContent} ${time.textContent} ${heading}`;
        });
      }, names);
      const months =
        "January February March April May June July August September October November December";
      expect(places).toEqual(
        days.map(({ date }) => {
          const day = new Date(`${date}T00:00:00Z`);
          const month = months.split(" ")[day.getUTCMonth()];
          return `${names[day.getUTCDay()]} ${day.getUTCDate()} ${month} ${day.getUTCFullYear()}`;
        }),
      );
      const corners = await page.getByRole("listitem").evaluateAll((items) =>
        items.map((item) => {
          const { x, y } = item.getBoundingClientRect();
          return `${x} ${y}`;
        }),
      );
      expect(new Set(corners).size).toBe(365);
    });
  });
}

test("@phase10 an unknown room type in the address leads to the first one", async ({
  page,
  website,
}) => {
  // docs/08, "Rules for all screens". For example an old bookmark.
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const [first] = await fromServer<RoomType[]>(page, website, "/api/room-types");
  for (const id of ["999999", "abc"]) {
    await page.goto(`${website.address}/calendar?room_type=${id}`);
    await expect(page.getByLabel("Room type")).toHaveValue(String(first?.id));
    await expect(page.locator("time")).toHaveCount(365);
  }
});

test("@phase10 after the session has ended, the manager comes back to the same room type", async ({
  page,
  website,
}) => {
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const chooser = page.getByLabel("Room type");
  await page.context().clearCookies();
  await chooser.selectOption({ index: 1 });
  await page.getByLabel("Email").fill(accounts.manager.email);
  await page.getByLabel("Password").fill(accounts.manager.password);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.locator("time")).toHaveCount(365);
  const [, second] = await fromServer<RoomType[]>(page, website, "/api/room-types");
  await expect(chooser).toHaveValue(String(second?.id));
});

test("@phase10 a failure of the server is shown with its request id, and the list stays", async ({
  page,
  website,
}) => {
  // docs/10, "Errors"
  const refusal = {
    code: "unavailable",
    message: "Something went wrong. Try again",
    request_id: "0123456789ab",
    fields: [],
  };
  const calendars = "**/api/room-types/*/calendar";
  await page.route(calendars, (route) => route.fulfill({ status: 503, json: refusal }));
  await signIn(page, website);
  await expect(page.getByRole("alert")).toContainText("The calendar could not be loaded");
  await expect(page.getByRole("alert")).toContainText("0123456789ab");
  await expect(page.locator("[aria-busy=true]")).toHaveCount(0);
  await page.unroute(calendars);

  // The manager can also choose another room type, and goes on with the keyboard where they were.
  const chooser = page.getByLabel("Room type");
  await chooser.focus();
  await chooser.selectOption({ index: 1 });
  await expect(page.locator("time")).toHaveCount(365);
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(chooser).toBeFocused();
});

test("@phase10 the full name of the room type can be read", async ({ page, largeWebsite }) => {
  // On a phone, a closed selection field cuts a name of 60 characters off.
  await signIn(page, largeWebsite);
  await expect(page.locator("time")).toHaveCount(365);
  const roomTypes = await fromServer<RoomType[]>(page, largeWebsite, "/api/room-types");
  const longest = roomTypes.find(({ name }) => name.length === 60);
  if (!longest) throw new Error("the large sample data has no name of 60 characters");
  await page.getByLabel("Room type").selectOption(String(longest.id));
  const text = page.locator("p", { hasText: longest.name });
  await expect(text).toBeVisible();
  expect(await text.evaluate((p) => p.scrollWidth <= p.clientWidth)).toBe(true);
});

test("@phase10 an answer that the screen does not understand is not an empty page", async ({
  page,
  website,
}) => {
  // docs/08, "Rules for all screens". For example when a new version of the server has started, and
  // a page of the old version is still open.
  const calendars = "**/api/room-types/*/calendar";
  await page.route(calendars, (route) => route.fulfill({ json: {} }));
  await signIn(page, website);
  await expect(page.getByText("Something went wrong. Try again")).toBeVisible();
  await page.unroute(calendars);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("time")).toHaveCount(365);
});

test("@phase10 a late failure does not replace the calendar either", async ({ page, website }) => {
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const [, second, third] = await fromServer<RoomType[]>(page, website, "/api/room-types");
  let fail = () => {};
  const failure = new Promise<void>((resolve) => {
    fail = resolve;
  });
  const address = `**/api/room-types/${second?.id}/calendar`;
  await page.route(address, async (route) => {
    await failure;
    await route.fulfill({ status: 502, body: "<h1>Bad gateway</h1>" });
  });
  const chooser = page.getByLabel("Room type");
  await chooser.selectOption(String(second?.id));
  await chooser.selectOption(String(third?.id));
  await expect(page.locator("time")).toHaveCount(365);
  const lateAnswer = page.waitForResponse(address);
  fail();
  await (await lateAnswer).finished();
  await page.evaluate(() => new Promise((done) => setTimeout(done, 100)));
  await expect(page.getByRole("alert")).toHaveCount(0);
  await expect(page.locator("time")).toHaveCount(365);
});

test("@phase10 'Try again' asks for new room types when another manager has signed in", async ({
  page,
  website,
}) => {
  // Both tabs of a browser have the same session. The first one still shows the old room types.
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const other = await page.context().newPage();
  await other.goto(website.address);
  await other.getByRole("button", { name: "Sign out" }).click();
  await other.getByLabel("Email").fill(accounts.managerWithoutRooms.email);
  await other.getByLabel("Password").fill(accounts.managerWithoutRooms.password);
  await other.getByRole("button", { name: "Sign in" }).click();
  await expect(other.getByText("No room types yet")).toBeVisible();

  await page.getByLabel("Room type").selectOption({ index: 1 });
  await expect(page.getByRole("alert")).toContainText("The calendar could not be loaded");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByText("No room types yet")).toBeVisible();
  await expect(page.locator("[aria-busy=true]")).toHaveCount(0);
});

test("@phase10 an administrator who has signed in meanwhile does not see the calendar", async ({
  page,
  website,
}) => {
  // docs/08, "Rules for all screens". Here "Try again" would never help.
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  await page.context().clearCookies();
  await signIn(await page.context().newPage(), website, accounts.administrator);
  await expect.poll(async () => (await page.context().cookies()).length).toBe(1);

  await page.getByLabel("Room type").selectOption({ index: 1 });
  const title = page.getByRole("heading", { level: 1 });
  await expect(title).toHaveText("You are not allowed to see this page");
  await expect(page.getByRole("button", { name: "Try again" })).toHaveCount(0);
});

test("@phase10 every level has its own colour", async ({ page, website }) => {
  // docs/08, "Rules for all screens": the level is a word, and it is also shown as a colour.
  await signIn(page, website);
  await expect(page.locator("time")).toHaveCount(365);
  const pairs = await page.getByRole("listitem").evaluateAll((items) =>
    items.map((item) => {
      const level = item.textContent?.match(/Low|Medium|High/)?.[0];
      return `${level} ${getComputedStyle(item).backgroundColor}`;
    }),
  );
  const different = [...new Set(pairs)];
  expect(different).toHaveLength(3);
  expect(new Set(different.map((pair) => pair.replace(/^\w+ /, ""))).size).toBe(3);
});
