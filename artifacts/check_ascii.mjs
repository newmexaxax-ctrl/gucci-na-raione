import assert from 'node:assert/strict';
import { chromium } from '@playwright/test';
import { fileURLToPath } from 'node:url';

const browser = await chromium.launch({ headless: true });
try {
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto(new URL('./scooter-ascii.html', import.meta.url).href);
  for (const [width, height] of [[1920, 1080], [390, 844], [844, 390], [2560, 1440]]) {
    await page.setViewportSize({ width, height });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const fit = await page.locator('pre:visible').boundingBox();
    assert.ok(fit.x <= 1 && fit.y <= 1 && fit.x + fit.width >= width - 1 && fit.y + fit.height >= height - 1, `Art must cover ${width}x${height}: ${JSON.stringify(fit)}`);
    assert.equal(await page.locator('pre:visible').getAttribute('data-layout'), width > height ? 'desktop' : 'mobile');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight), true);
    if (width === 390) await page.screenshot({ path: fileURLToPath(new URL('./scooter-ascii-mobile.png', import.meta.url)) });
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  const result = await page.evaluate(() => {
    const active = [...document.querySelectorAll('pre')].find(art => getComputedStyle(art).display !== 'none');
    const glyphs = [...active.querySelectorAll('span')];
    const animated = [...active.querySelectorAll('.glint')];
    const snapshot = () => glyphs.map(glyph => {
      const rect = glyph.getBoundingClientRect();
      return [glyph.textContent, rect.x, rect.y, rect.width, rect.height];
    });
    const animations = document.getAnimations();
    animations.forEach(animation => { animation.pause(); animation.currentTime = 0; });
    const before = snapshot();
    const initial = animated.map(glyph => Number(getComputedStyle(glyph).opacity));
    animations.forEach(animation => { animation.currentTime = 1200; });
    return {
      count: animations.length,
      change: Math.max(...animated.map((glyph, index) => Math.abs(Number(getComputedStyle(glyph).opacity) - initial[index]))),
      stable: JSON.stringify(before) === JSON.stringify(snapshot()),
    };
  });
  assert.ok(result.count > 0, 'There must be animated highlights');
  assert.ok(result.change > 0.25, `Highlights must visibly change within 1.2 seconds: ${result.change}`);
  assert.equal(result.stable, true, 'Characters and their positions must remain fixed');
  await page.screenshot({ path: fileURLToPath(new URL('./scooter-ascii-browser.png', import.meta.url)) });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  assert.equal(await page.evaluate(() => document.getAnimations().length), 0);
  assert.deepEqual(errors, []);
  console.log('PASS:', result, 'reduced motion respected; no page errors');
} finally {
  await browser.close();
}
