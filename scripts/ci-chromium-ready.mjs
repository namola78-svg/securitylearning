// Validate the locked browser against the runner before requesting OS packages.
// No application is started and no product assertion is retried here.
import { createRequire } from 'node:module';
import { resolve, dirname } from 'node:path';
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const require = createRequire(resolve('package.json'));
const { chromium } = require('playwright');
const { version: playwrightVersion } = require('playwright/package.json');
const output = resolve(process.argv[2]);
mkdirSync(dirname(output), { recursive: true });
let browser;
const result = { utc: new Date().toISOString(), playwrightVersion, declaredChromiumExecutable: chromium.executablePath() };
try {
  // executablePath() declares full Chromium even for an only-shell install.
  // The actual default headless executable is selected and validated by launch().
  browser = await chromium.launch({ headless: true, timeout: 30000 });
  result.browserVersion = browser.version();
  const page = await browser.newPage();
  await page.setContent('<!doctype html><html lang="ko"><meta charset="utf-8"><title>CI readiness</title><body><button>기동 확인</button></body></html>');
  if (await page.getByRole('button', { name: '기동 확인' }).count() !== 1) throw new Error('Browser DOM readiness failed');
  result.status = 'PASS';
} catch (error) {
  result.status = 'FAIL';
  result.error = error.stack ?? String(error);
  process.exitCode = 1;
} finally {
  await browser?.close();
  let attempts = [];
  try { attempts = JSON.parse(readFileSync(output, 'utf8')); } catch {}
  attempts.push(result);
  writeFileSync(output, JSON.stringify(attempts, null, 2) + '\n');
  console.log(JSON.stringify(result));
}
