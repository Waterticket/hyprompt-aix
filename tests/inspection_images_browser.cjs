const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');
const fs = require('fs');
const assert = require('node:assert/strict');

(async () => {
  // Run only against a dedicated empty QA database.
  const base = process.env.KICKLOG_QA_URL || 'http://127.0.0.1:5093';
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(base + '/scooters/new');
    await page.locator('#nickname').fill('사진 첨부 검수');
    await page.locator('#manufacturer').fill('Test');
    await page.locator('#model').fill('Photo');
    await page.getByRole('button', { name: '킥보드 등록하기', exact: true }).click();
    await page.waitForURL('**/scooters/1');
    await page.goto(base + '/inspections/new');
    const input = page.locator('#images');
    const buffer = fs.readFileSync('app/static/icons/icon-192.png');
    const image = name => ({ name, mimeType: 'image/png', buffer });
    await input.setInputFiles([image('타이어.png'), image('브레이크.png')]);
    assert.equal(await page.locator('#images-preview img').count(), 2);
    await input.setInputFiles(image('충전 단자.png'));
    assert.equal(await page.locator('#images-preview img').count(), 3);
    assert.equal(await input.evaluate(input => input.files.length), 3);
    await page.getByRole('button', { name: '브레이크.png 첨부 삭제' }).click();
    assert.equal(await input.evaluate(input => input.files.length), 2);
    await input.setInputFiles([image('a.png'), image('b.png'), image('c.png'), image('d.png')]);
    assert.match(await page.locator('#images-error').innerText(), /최대 5장/);
    assert.equal(await input.evaluate(input => input.files.length), 2);
    await input.setInputFiles({ name: 'big.png', mimeType: 'image/png', buffer: Buffer.alloc(5 * 1024 * 1024 + 1) });
    assert.match(await page.locator('#images-error').innerText(), /5MB/);
    await input.setInputFiles({ name: 'bad.svg', mimeType: 'image/svg+xml', buffer: Buffer.from('<svg/>') });
    assert.match(await page.locator('#images-error').innerText(), /JPEG/);
    await input.setInputFiles(image('기기.png'));
    assert.equal(await page.locator('#images-error').innerText(), '');
    assert.equal(await input.evaluate(input => input.files.length), 3);
    for (const key of ['tire', 'brake', 'battery_body', 'charger_port']) await page.locator('#' + key).selectOption('ok');
    await page.locator('#impact_water_result').selectOption('no');
    await page.locator('#notes').fill('이미지 첨부 검수');
    fs.mkdirSync('tmp', { recursive: true });
    for (const width of [390, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.screenshot({ path: `tmp/inspection-images-form-${width}.png`, fullPage: true, animations: 'disabled' });
    }
    await page.getByRole('button', { name: '점검 결과 저장하기' }).click();
    await page.waitForURL('**/records/inspection/1');
    assert.equal(await page.locator('.image-gallery img').count(), 3);
    for (const image of await page.locator('.image-gallery img').all()) {
      await image.scrollIntoViewIfNeeded();
      await image.evaluate(image => image.decode());
      assert.equal(await image.evaluate(image => image.naturalWidth), 192);
    }
    assert.equal(await page.getByRole('link', { name: /브레이크/ }).count(), 0);
    for (const width of [390, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.evaluate(() => window.scrollTo(0, 0));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.screenshot({ path: `tmp/inspection-images-detail-${width}.png`, fullPage: true, animations: 'disabled' });
    }
    const popupPromise = page.waitForEvent('popup');
    await page.getByRole('link', { name: '타이어.png 원본 보기 (새 창)', exact: true }).click();
    const popup = await popupPromise;
    await popup.waitForLoadState();
    assert.match(popup.url(), /\/records\/inspection\/1\/images\/\d+$/);
    await popup.close();
    assert.deepEqual(errors, []);
    console.log('Image browser QA passed: append/remove, count/type/size validation, saved photos, original view, 390/768/1440px layouts.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
