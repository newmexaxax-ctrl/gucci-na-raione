import { expect, test } from '@playwright/test';

test('scooter loads over the house, rotates, stops on drag, zooms, pans and resets without console errors', async ({ page }) => {
  test.setTimeout(90000);
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  const response = page.waitForResponse(response => response.url().endsWith('/assets/42i_Lets_II.glb'));
  await page.goto('/');
  await page.locator('.portal').evaluate(element => window.scrollTo(0, element.clientHeight - innerHeight));
  expect((await response).status()).toBe(200);
  const viewer = page.getByRole('group', { name: 'Мопед во дворе' });
  const canvas = viewer.locator('canvas');
  await expect(viewer.locator('[aria-busy]')).toHaveAttribute('aria-busy', 'false');
  await expect(page.locator('.logo-outro')).toHaveCSS('opacity', '1');
  await expect(canvas).toBeInViewport({ ratio: 0.99 });
  // Canvas screenshots include the animated background through WebGL transparency.
  await page.frameLocator('iframe[title="Анимированный ASCII-арт"]').locator('body').evaluate(body => {
    const style = document.createElement('style');
    style.textContent = '* { animation: none !important; }';
    body.appendChild(style);
  });
  const first = await canvas.screenshot();
  await expect.poll(async () => first.equals(await canvas.screenshot())).toBe(false);
  await page.screenshot({ path: 'test-results/scooter-desktop.png' });

  const box = await canvas.boundingBox();
  const x = box.x + box.width / 2;
  const y = box.y + box.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 140, y + 20, { steps: 12 });
  await page.mouse.up();
  let previous = await canvas.screenshot();
  await expect.poll(async () => {
    const next = await canvas.screenshot();
    const difference = await page.evaluate(async ({ before, after }) => {
      const images = await Promise.all([before, after].map(async source => createImageBitmap(await (await fetch(`data:image/png;base64,${source}`)).blob())));
      const buffer = document.createElement('canvas');
      buffer.width = images[0].width;
      buffer.height = images[0].height;
      const context = buffer.getContext('2d', { willReadFrequently: true });
      const pixels = images.map(image => {
        context.clearRect(0, 0, buffer.width, buffer.height);
        context.drawImage(image, 0, 0);
        image.close();
        return context.getImageData(0, 0, buffer.width, buffer.height).data;
      });
      let changed = 0;
      for (let index = 0; index < pixels[0].length; index += 4) {
        if (Math.max(...[0, 1, 2].map(channel => Math.abs(pixels[0][index + channel] - pixels[1][index + channel]))) > 20) changed++;
      }
      return changed / (buffer.width * buffer.height);
    }, { before: previous.toString('base64'), after: next.toString('base64') });
    previous = next;
    return difference;
  }, { timeout: 15000 }).toBeLessThan(0.001);
  const stopped = await canvas.screenshot();

  await page.mouse.wheel(0, -250);
  await expect.poll(async () => stopped.equals(await canvas.screenshot())).toBe(false);
  const zoomed = await canvas.screenshot();
  await page.mouse.down({ button: 'right' });
  await page.mouse.move(x + 190, y - 20, { steps: 10 });
  await page.mouse.up({ button: 'right' });
  await expect.poll(async () => zoomed.equals(await canvas.screenshot())).toBe(false);
  await page.getByRole('button', { name: 'Сброс вида' }).click();
  const reset = await canvas.screenshot();
  await expect.poll(async () => reset.equals(await canvas.screenshot())).toBe(false);
  await page.setViewportSize({ width: 900, height: 650 });
  await expect(canvas).toHaveCSS('width', '900px');
  await expect(canvas).toBeInViewport({ ratio: 0.99 });
  expect(errors).toEqual([]);
});

test('mobile scooter fits the courtyard and supports touch controls', async ({ page, context }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await page.locator('.portal').evaluate(el => window.scrollTo(0, el.clientHeight - innerHeight));
  await expect(page.locator('.scooter-viewer__scene')).toHaveAttribute('aria-busy', 'false');
  const canvas = page.locator('.scooter-viewer canvas');
  await page.screenshot({ path: 'test-results/scooter-mobile.png' });
  const first = await canvas.screenshot();
  const cdp = await context.newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: 145, y: 550 }, { x: 245, y: 550 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x: 115, y: 550 }, { x: 275, y: 550 }] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
  await expect.poll(async () => first.equals(await canvas.screenshot())).toBe(false);
  await page.getByRole('button', { name: 'Сброс вида' }).click();
  await expect(canvas).toBeInViewport({ ratio: 0.99 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test('failed model request shows an error instead of an endless loading message', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.route('**/assets/42i_Lets_II.glb', route => route.fulfill({ status: 503, body: 'Unavailable' }));
  await page.goto('/');
  await page.locator('.portal').evaluate(el => window.scrollTo(0, el.clientHeight - innerHeight));
  await expect(page.getByRole('status')).toHaveText('Не удалось загрузить мопед. Обновите страницу.');
});
