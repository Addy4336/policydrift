import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://127.0.0.1:3188", channel: process.env.PW_CHANNEL },
  webServer: {
    command: process.env.PW_PRODUCTION === "1" ? "npm run start -- --hostname 127.0.0.1 --port 3188" : "npm run dev -- --hostname 127.0.0.1 --port 3188",
    url: "http://127.0.0.1:3188",
    reuseExistingServer: false,
    timeout: 120000,
  },
});
