const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'kicklog-pwa-'));
  let browser;
  try {
    const context = await chromium.launchPersistentContext(profile, {
      headless: true, channel: 'chrome', viewport: { width: 390, height: 844 },
    });
    browser = context.browser();
    const base = process.env.KICKLOG_QA_URL || 'http://127.0.0.1:5087';
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));

    // Seed old and unrelated caches before the first worker activates.
    await page.goto(base + '/offline');
    await page.evaluate(async () => {
      await caches.open('kicklog-pwa-/-obsolete');
      await caches.open('another-app-cache');
    });
    await page.goto(base);
    await page.waitForFunction(() => !!navigator.serviceWorker.controller);
    const cacheState = await page.evaluate(async () => {
      const names = await caches.keys();
      const own = names.filter(name => name.startsWith('kicklog-pwa-/-'));
      const requests = await (await caches.open(own[0])).keys();
      return { names, own, urls: requests.map(request => new URL(request.url).pathname) };
    });
    assert.equal(cacheState.own.length, 1);
    assert(!cacheState.names.includes('kicklog-pwa-/-obsolete'));
    assert(cacheState.names.includes('another-app-cache'));
    assert(cacheState.urls.every(path => path.startsWith('/static/') || path === '/offline'));
    assert.equal(cacheState.urls.length, 9);

    const cdp = await context.newCDPSession(page);
    await cdp.send('Page.enable');
    const manifest = await cdp.send('Page.getAppManifest');
    assert.equal(manifest.errors.length, 0, JSON.stringify(manifest.errors));
    const installability = await cdp.send('Page.getInstallabilityErrors');
    assert.equal(installability.installabilityErrors.length, 0, JSON.stringify(installability));

    await page.goto(base + '/scooters/new');
    await page.locator('#nickname').fill('PWA 연결 복구 테스트');
    await page.locator('#manufacturer').fill('Other');
    await page.locator('#model').fill('PWA-Test');
    await context.setOffline(true);
    await page.locator('#connection-status').waitFor({ state: 'visible' });
    const submit = page.getByRole('button', { name: '킥보드 등록하기', exact: true });
    await submit.click();
    assert.equal(await page.locator('#nickname').inputValue(), 'PWA 연결 복구 테스트');
    assert.equal(await submit.isEnabled(), true);
    assert(new URL(page.url()).pathname === '/scooters/new');
    assert.equal(await page.evaluate(async () => {
      try { await fetch('/scooters', { method: 'POST', body: 'offline=1' }); return false; }
      catch { return true; }
    }), true, 'POST must fail offline without being queued or replaced by HTML');

    const offlinePage = await context.newPage();
    await offlinePage.goto(base + '/records/inspection/999');
    assert.equal(await offlinePage.title(), '연결 확인 · 킥로그');
    assert.equal(await offlinePage.getByRole('heading', { name: '인터넷 연결을 확인해주세요' }).count(), 1);
    assert.equal(await offlinePage.evaluate(() => getComputedStyle(document.body).backgroundColor), 'rgb(244, 246, 243)');
    assert.equal(await offlinePage.evaluate(() => document.images[0].naturalWidth), 192);
    await offlinePage.getByRole('button', { name: '다시 시도' }).click();
    await offlinePage.getByRole('heading', { name: '인터넷 연결을 확인해주세요' }).waitFor();
    await context.setOffline(false);
    await page.locator('#connection-status').waitFor({ state: 'hidden' });
    await submit.click();
    await page.waitForURL(/\/scooters\/\d+$/);
    assert(await page.getByText('킥보드를 등록했습니다.').count());
    await offlinePage.getByRole('link', { name: '대시보드로' }).click();
    assert.equal(await offlinePage.title(), '대시보드 · 킥로그');

    // Browser install events are simulated; OS installation still requires a device check.
    await page.evaluate(() => {
      window.testInstallPrompts = 0;
      const event = new Event('beforeinstallprompt', { cancelable: true });
      event.prompt = async () => { window.testInstallPrompts += 1; };
      event.userChoice = Promise.resolve({ outcome: 'dismissed' });
      window.dispatchEvent(event);
    });
    await page.getByRole('button', { name: '킥로그 앱 설치' }).click();
    assert.equal(await page.evaluate(() => window.testInstallPrompts), 1);
    assert.equal(await page.locator('#install-app').isVisible(), false);
    await page.evaluate(() => window.dispatchEvent(new Event('appinstalled')));
    assert.equal(await page.locator('#install-app').isVisible(), false);

    for (const width of [390, 844, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `overflow at ${width}px`);
    }
    const ios = await browser.newContext({
      userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1',
      viewport: { width: 390, height: 844 },
    });
    const iosPage = await ios.newPage();
    await iosPage.goto(base);
    assert.equal(await iosPage.locator('#ios-install-help').isVisible(), true);
    await ios.addInitScript(() => {
      Object.defineProperty(navigator, 'standalone', { value: true });
    });
    await iosPage.reload();
    assert.equal(await iosPage.locator('#ios-install-help').isVisible(), false);
    assert.deepEqual(errors, []);
    console.log('PWA browser checks passed: manifest/installability, worker activation, scoped cache cleanup, static-only cache, offline deep links/retry, offline form preservation, POST bypass, reconnect/save, install events, iOS help, responsive layout.');
  } finally {
    if (browser) await browser.close();
    fs.rmSync(profile, { recursive: true, force: true });
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
