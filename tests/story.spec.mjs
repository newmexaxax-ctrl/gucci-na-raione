import { expect, test } from '@playwright/test';

test('the bare Привет portal zooms through р and restores the window on return', async ({ page }) => {
  expect((await page.goto('/'))?.status()).toBe(200);
  const portal = page.getByRole('region', { name: 'Привет', exact: true });
  await expect(portal.getByRole('heading', { name: 'Привет', exact: true })).toBeAttached();
  await expect(portal.getByRole('banner')).toHaveCount(0);
  await expect(portal.getByText(/коллекция 01|листай, чтобы войти|частный показ|двор № 01/i)).toHaveCount(0);
  const canvas = portal.locator('.portal__surface');
  const background = portal.locator('.portal__photo');
  const art = page.frameLocator('iframe[title="Анимированный ASCII-арт"]');
  const painted = () => canvas.evaluate((element) => {
    const row = element.getContext('2d').getImageData(0, Math.floor(element.height / 2), element.width, 1).data;
    let solid = 0;
    for (let i = 3; i < row.length; i += 4) if (row[i] === 255) solid++;
    return solid / element.width;
  });

  await expect(portal.locator('iframe')).toHaveCount(1);
  const source = await portal.locator('iframe').evaluate(frame => frame.src);
  expect(new URL(source).origin).toBe(new URL(page.url()).origin);
  const illustration = await page.request.get(source);
  expect(illustration.headers()['content-type']).toContain('text/html');
  await expect(art.locator('pre[data-layout="desktop"]')).toBeVisible();
  await expect(art.locator('.glint').first()).toHaveCSS('animation-name', 'glint');
  await expect(background).toHaveCSS('opacity', '1');
  await expect.poll(painted).toBeGreaterThan(0.5);
  await expect.poll(painted).toBeLessThan(0.98);

  await portal.evaluate((el) => window.scrollTo(0, el.clientHeight - el.querySelector('canvas').clientHeight));
  await expect.poll(painted).toBe(0);
  await expect(page.getByRole('button', { name: 'Сброс вида' })).toBeVisible();
  await expect(page.locator('a, h2, footer')).toHaveCount(0);
  expect(await page.evaluate(() => Math.abs(document.querySelector('main').getBoundingClientRect().bottom - innerHeight))).toBeLessThanOrEqual(1);
  await expect(background).toBeInViewport({ ratio: 0.99 });

  await page.evaluate(() => window.scrollTo(0, 0));
  await expect.poll(painted).toBeGreaterThan(0.5);
  await expect.poll(painted).toBeLessThan(0.98);
});

test.describe('mobile', () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, reducedMotion: 'reduce' });

  test('reduced motion keeps Привет and scrolling before revealing the mobile ASCII background', async ({ page }) => {
    expect((await page.goto('/'))?.status()).toBe(200);
    const canvas = page.locator('.portal__surface');
    await expect(canvas).toBeVisible();
    await expect(page.getByRole('button', { name: 'Сброс вида' })).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollHeight > innerHeight)).toBe(true);
    await page.locator('.portal').evaluate(el => window.scrollTo(0, el.clientHeight - innerHeight));
    const background = page.locator('.portal__photo');
    const art = page.frameLocator('iframe[title="Анимированный ASCII-арт"]');
    await expect(background).toBeInViewport({ ratio: 0.99 });
    await expect(background).toHaveCSS('opacity', '1');
    await expect(art.locator('pre[data-layout="mobile"]')).toBeVisible();
    await expect(art.locator('pre[data-layout="desktop"]')).toBeHidden();
    await expect(art.locator('.glint').first()).toHaveCSS('animation-name', 'none');
    await expect(page.getByRole('button', { name: 'Сброс вида' })).toBeVisible();
    await expect(page.locator('a, h2, footer')).toHaveCount(0);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
    await page.reload();
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(0);
    await expect(canvas).toBeVisible();
    await expect(page.getByRole('button', { name: 'Сброс вида' })).toHaveCount(0);
  });
});

test('reload starts at Привет instead of restoring the 3D view', async ({ page }) => {
  await page.goto('/');
  await page.locator('.portal').evaluate(el => window.scrollTo(0, el.clientHeight - innerHeight));
  await expect(page.getByRole('button', { name: 'Сброс вида' })).toBeVisible();
  await page.reload();
  await expect.poll(() => page.evaluate(() => scrollY)).toBe(0);
  await expect(page.getByRole('button', { name: 'Сброс вида' })).toHaveCount(0);
  await expect(page.locator('.portal__surface')).toBeVisible();
});
