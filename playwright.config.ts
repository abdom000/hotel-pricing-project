import { defineConfig, devices } from "@playwright/test";

// Every test of the screens runs in three browser engines and at two widths (NFR-2).
const engines = [
  { name: "chrome", device: devices["Desktop Chrome"] },
  { name: "safari", device: devices["Desktop Safari"] },
  { name: "firefox", device: devices["Desktop Firefox"] },
];
const widths = [360, 1280];

// "make check PHASE=8" runs only the tests marked with @phase1 to @phase8.
const lastPhase = Number(process.env.PHASE ?? 12);
const phases = Array.from({ length: lastPhase }, (_, index) => `@phase${index + 1}\\b`);

export default defineConfig({
  testDir: "tests/screens",
  grep: new RegExp(phases.join("|")),
  reporter: "list",
  use: { ignoreHTTPSErrors: true }, // the tests make their own certificate
  projects: engines.flatMap(({ name, device }) =>
    widths.map((width) => ({
      name: `${name} ${width}`,
      use: { ...device, viewport: { width, height: 800 } },
    })),
  ),
});
