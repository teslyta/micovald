const { chromium } = require('/root/node_modules/playwright');
const fs = require('fs');
const { execSync } = require('child_process');

(async () => {
  const BASE = 'http://127.0.0.1:8889';
  const browser = await chromium.launch({ args: ['--no-sandbox', '--disable-gpu'] });

  // 1. ПК (1366x900)
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
  const page = await ctx.newPage();

  // Главная с избранным (2), корзиной (3), кнопкой - [3] + и портретом Веры
  await page.goto(BASE + '/?demo_showcase=1', { waitUntil: 'networkidle' });
  await page.waitForTimeout(500); await page.evaluate(() => { document.querySelectorAll('#chat-box, #mico-chat-win, [id*="chat-panel"]').forEach(el => { if (!el.classList.contains('open')) el.style.display = 'none'; }); }); /* hide_chat_done */
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/01_pc_home.png' });

  // Карточка товара (первый товар из каталога)
  const firstHref = await page.locator('a.prod-link').first().getAttribute('href');
  await page.goto(BASE + (firstHref || '/product/1'), { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/02_pc_product_chat.png' });

  // Корзина с товарами, зачёркнутыми ценами и сводкой под товарами
  await page.goto(BASE + '/cart?demo_cart=1', { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/03_pc_cart.png' });

  // Вход и 2FA: подписываем настоящую сессию admin под точный User-Agent браузера и снимаем /login + /owner
  const ua = await page.evaluate(() => navigator.userAgent);
  const admCookie = execSync(
    'docker compose exec -T -e UA web python3 -c "import os; from security import sign_session; print(sign_session(\'admin\', os.environ[\'UA\']))"',
    { env: { ...process.env, UA: ua } }
  ).toString().trim();

  // Скриншот /login (с демонстрацией заполнения 2FA)
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
  await page.locator('form input').nth(0).fill('admin', { timeout: 3000 }).catch(() => {});
  await page.locator('form input[type="password"]').first().fill('••••••••••••', { timeout: 3000 }).catch(() => {});
  await page.locator('input[name*="otp"], input[name*="code"]').first().fill('482915', { timeout: 3000 }).catch(() => {});
  await page.waitForTimeout(200);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/04_pc_2fa.png' });

  // Устанавливаем куку авторизованного администратора и снимаем 3 вкладки кабинета владельца
  await ctx.addCookies([{ name: 'user', value: admCookie, url: BASE }]);

  await page.goto(BASE + '/owner?tab=chats', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/05_pc_adm_chats.png' });

  await page.goto(BASE + '/owner?tab=orders', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/06_pc_adm_orders.png' });

  await page.goto(BASE + '/owner?tab=stock', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/07_pc_adm_stock.png' });

  // 2. Мобильная версия (390x844)
  const mctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true });
  const mpage = await mctx.newPage();
  await mpage.goto(BASE + '/?demo_showcase=1', { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/01_mob_home_v2.png' });

  await mpage.goto(BASE + (firstHref || '/product/1'), { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/02_mob_product_chat.png' });

  await mpage.goto(BASE + '/cart?demo_cart=1', { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/03_mob_cart.png' });

  await browser.close();
  console.log('ALL_AUTHENTICATED_SCREENSHOTS_OK');
})();
