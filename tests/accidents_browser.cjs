const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');

(async () => {
  // Use a dedicated empty QA server; this test creates one accident record.
  const base = process.env.KICKLOG_QA_URL || 'http://127.0.0.1:5094';
  const browser = await chromium.launch({ headless: true, channel: 'chrome' });
  try {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 } });
    const errors = [];
    fs.mkdirSync('tmp', { recursive: true });
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(base + '/');
    await page.getByRole('navigation', { name: '모바일 메뉴' }).getByRole('link', { name: '사고 신고' }).click();
    await page.waitForURL('**/accidents');
    assert.equal(decodeURIComponent(await page.locator('#emergency-sms').getAttribute('href')),
      'sms:01012345678?body=[킥보드 사고 신고] 현재위치: OO시 OO은행 근처, 구급차 필요합니다.');
    // Capture the link click without opening an OS messaging application.
    await page.locator('#emergency-sms').evaluate(link => link.addEventListener('click', event => {
      event.preventDefault(); window.smsClicked = true;
    }));
    await page.locator('#emergency-sms').click();
    assert.equal(await page.evaluate(() => window.smsClicked), true);
    const requests = [];
    const track = request => requests.push(request.url());
    page.on('request', track);
    await page.getByRole('button', { name: '점검 PDF A 보험사로 전송' }).click();
    assert.equal(await page.getByRole('dialog', { name: 'A 보험사로 PDF가 전송되었습니다.' }).isVisible(), true);
    await page.screenshot({ path: 'tmp/accidents-popup-390.png' });
    await page.getByRole('button', { name: '확인', exact: true }).click();
    assert.equal(await page.locator('#insurance-confirm').isVisible(), false);
    page.off('request', track);
    assert.deepEqual(requests, []);
    const image = name => ({ name, mimeType: 'image/png', buffer: fs.readFileSync('app/static/icons/icon-192.png') });
    const input = page.locator('#images');
    await input.setInputFiles([image('사고 현장.png'), image('삭제할 사진.png')]);
    await input.setInputFiles(image('기기 상태.png'));
    assert.equal(await page.locator('#images-preview img').count(), 3);
    await page.getByRole('button', { name: '삭제할 사진.png 첨부 삭제' }).click();
    assert.equal(await input.evaluate(input => input.files.length), 2);
    await input.setInputFiles([image('a.png'), image('b.png'), image('c.png'), image('d.png')]);
    assert.match(await page.locator('#images-error').innerText(), /최대 5장/);
    assert.equal(await input.evaluate(input => input.files.length), 2);
    await input.setInputFiles(image('주변 도로.png'));
    await page.locator('#location').fill('OO시 OO은행 앞');
    await page.locator('#notes').fill('사고 현장과 기기 사진 저장 검수');
    for (const width of [320, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.screenshot({ path: `tmp/accidents-form-${width}.png`, fullPage: true });
    }
    await page.getByRole('button', { name: '사고 기록 저장하기' }).click();
    await page.waitForURL('**/accidents/1');
    assert.equal(await page.locator('.image-gallery img').count(), 3);
    for (const image of await page.locator('.image-gallery img').all()) {
      await image.scrollIntoViewIfNeeded();
      await image.evaluate(image => image.decode());
      assert.equal(await image.evaluate(image => image.naturalWidth), 192);
    }
    for (const width of [320, 390, 768, 1440]) {
      await page.setViewportSize({ width, height: 1000 });
      await page.evaluate(() => { document.activeElement.blur(); window.scrollTo(0, 0); });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await page.screenshot({ path: `tmp/accidents-detail-${width}.png`, fullPage: true });
    }
    await page.goto(base + '/accidents');
    await page.getByRole('link', { name: /기기 미지정.*OO시 OO은행 앞/ }).click();
    await page.waitForURL('**/accidents/1');
    assert.deepEqual(errors, []);
    console.log('Accident browser QA passed: SMS link, dummy popup without network requests, photo append/remove/save, recent record, 320/390/768/1440px layouts.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exit(1); });
