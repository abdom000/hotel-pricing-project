// Starts the real website for the tests of the screens: the real server, a new database with the
// sample data, and nothing replaced by a stand-in.
//
// A small HTTPS proxy stands in front of the server, as it does on Amvera. Without HTTPS, Safari
// refuses the cookie of ADR-011, also on this computer. Chrome and Firefox accept it.

import { type ChildProcess, execFileSync, spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, readFileSync } from "node:fs";
import { request as httpRequest } from "node:http";
import { createServer as createHttpsServer, type Server } from "node:https";
import { type AddressInfo, createServer } from "node:net";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { test as base, expect, type Page } from "@playwright/test";

const python = resolve(".venv/bin/python");

// The accounts in tests/data/accounts.csv. The passwords are new for every run.
const newPassword = () => randomBytes(16).toString("hex");
export const accounts = {
  manager: { email: "manager.one@example.test", password: newPassword() },
  managerWithoutRooms: { email: "manager.two@example.test", password: newPassword() },
  administrator: { email: "administrator@example.test", password: newPassword() },
};

export class Website {
  private server: ChildProcess | undefined;
  private readonly settings: Record<string, string>;

  private constructor(
    readonly address: string,
    private readonly proxy: Server,
    private readonly port: number,
    folder: string,
  ) {
    this.settings = {
      PATH: process.env.PATH ?? "",
      PYTHONPATH: resolve("server"),
      DATABASE_PATH: join(folder, "hotel.db"),
      PUBLIC_ADDRESS: address,
      PASSWORD_MANAGER_ONE: accounts.manager.password,
      PASSWORD_MANAGER_TWO: accounts.managerWithoutRooms.password,
      PASSWORD_ADMINISTRATOR: accounts.administrator.password,
    };
  }

  static async open(size: "small" | "large"): Promise<Website> {
    const folder = mkdtempSync(join(tmpdir(), "hotel-pricing-"));
    const port = await freePort();
    const proxy = await startProxy(folder, port);
    const { port: publicPort } = proxy.address() as AddressInfo;
    const website = new Website(`https://localhost:${publicPort}`, proxy, port, folder);
    website.run("migrate");
    website.run("setup", "--data", "tests/data");
    website.run("sample", size);
    await website.start();
    return website;
  }

  private run(...command: string[]): void {
    execFileSync(python, ["-m", "hotel_pricing", ...command], {
      env: this.settings,
      stdio: ["ignore", "ignore", "pipe"],
    });
  }

  async start(): Promise<void> {
    const command = ["-m", "hotel_pricing", "serve", "--port", String(this.port)];
    this.server = spawn(python, command, { env: this.settings, stdio: "ignore" });
    await expect
      .poll(() => isHealthy(this.port), { message: "the server does not answer" })
      .toBe(true);
  }

  async stop(): Promise<void> {
    if (!this.server) return;
    const ended = once(this.server, "exit");
    this.server.kill();
    this.server = undefined;
    await ended;
  }

  async close(): Promise<void> {
    await this.stop();
    this.proxy.closeAllConnections();
    this.proxy.close();
  }
}

async function isHealthy(port: number): Promise<boolean> {
  try {
    return (await fetch(`http://127.0.0.1:${port}/health`)).ok;
  } catch {
    return false;
  }
}

async function freePort(): Promise<number> {
  const probe = createServer().listen(0, "127.0.0.1");
  await once(probe, "listening");
  const { port } = probe.address() as AddressInfo;
  probe.close();
  return port;
}

// While the server is stopped, the proxy answers with a page of its own, like the one of a host.
async function startProxy(folder: string, port: number): Promise<Server> {
  const [key, certificate] = [join(folder, "key.pem"), join(folder, "certificate.pem")];
  const request = "req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=localhost";
  execFileSync("openssl", [...request.split(" "), "-keyout", key, "-out", certificate], {
    stdio: "ignore",
  });
  const files = { key: readFileSync(key), cert: readFileSync(certificate) };
  const proxy = createHttpsServer(files, (incoming, outgoing) => {
    const { method, headers, url: path } = incoming;
    const forwarded = httpRequest({ host: "127.0.0.1", port, method, path, headers }, (answer) => {
      outgoing.writeHead(answer.statusCode ?? 502, answer.headers);
      answer.pipe(outgoing);
    });
    forwarded.once("error", () => {
      outgoing.writeHead(502, { "Content-Type": "text/html" }).end("<h1>Bad gateway</h1>");
    });
    incoming.pipe(forwarded);
  }).listen(0, "127.0.0.1");
  await once(proxy, "listening");
  return proxy;
}

type Websites = { website: Website; largeWebsite: Website };

// One website for all tests of a worker. A test that stops it has to start it again.
export const test = base.extend<object, Websites>({
  website: [
    async ({ browserName: _ }, use) => {
      const website = await Website.open("small");
      await use(website);
      await website.close();
    },
    { scope: "worker" },
  ],
  largeWebsite: [
    async ({ browserName: _ }, use) => {
      const website = await Website.open("large");
      await use(website);
      await website.close();
    },
    { scope: "worker" },
  ],
});

export async function signIn(
  page: Page,
  website: Website,
  account: { email: string; password: string } = accounts.manager,
): Promise<void> {
  await page.goto(website.address);
  await page.getByLabel("Email").fill(account.email);
  await page.getByLabel("Password").fill(account.password);
  await page.getByRole("button", { name: "Sign in" }).click();
}

// Holds back the answers to some requests until release() is called. The answers are the real ones,
// they only come later.
export async function holdBack(
  page: Page,
  address: string | RegExp,
  method = "GET",
): Promise<{ release: () => void }> {
  let release = () => {};
  const signal = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route(address, async (route) => {
    if (route.request().method() === method) await signal;
    await route.continue();
  });
  return { release };
}

// NFR-2: "without scrolling sideways".
export async function expectNoSidewaysScrolling(page: Page): Promise<void> {
  const tooWide = await page.evaluate(() => {
    const { clientWidth, scrollWidth } = document.documentElement;
    return scrollWidth > clientWidth
      ? `the page is ${scrollWidth} pixels wide in a window of ${clientWidth}`
      : "";
  });
  expect(tooWide).toBe("");
}

export { expect };
