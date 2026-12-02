import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const origin = process.env.RESEARCHIQ_TEST_URL;

test("built landing page points to sign-in and the workspace", async () => {
  const html = await readFile(new URL("../.next/server/app/index.html", import.meta.url), "utf8");
  assert.match(html, /Find the evidence/);
  assert.match(html, /href="\/login"/);
  assert.match(html, /href="\/dashboard"/);
});

test("landing, login and health are available", { skip: !origin }, async () => {
  const landing = await fetch(new URL("/", origin));
  assert.equal(landing.status, 200);
  const html = await landing.text();
  assert.match(html, /Find the evidence/);
  assert.match(html, /href="\/dashboard"/);
  const login = await fetch(new URL("/login", origin));
  assert.equal(login.status, 200);
  assert.match(await login.text(), /type="password"/);
  const missing = await fetch(new URL("/missing-route", origin));
  assert.equal(missing.status, 404);
  const health = await fetch(new URL("/health", origin));
  assert.deepEqual(await health.json(), { status: "ok" });
});
