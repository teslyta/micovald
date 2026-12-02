const { chromium } = require('/root/node_modules/playwright');
const { execSync } = require('child_process');

(async () => {
  const BASE = 'https://localhost:8888';
  const browser = await chromium.launch({ args: ['--no-sandbox', '--disable-gpu', '--ignore-certificate-errors'] });

  const cleanOverlays = async (p, showBadge = false) => {
    await p.evaluate((sb) => {
      document.body.style.position = 'relative';
      let btn = document.querySelector('button[onclick*="toggleChatBox"]');
      if (btn && btn.parentElement) {
        let wrap = btn.parentElement;
        wrap.style.setProperty('position', 'absolute', 'important');
        wrap.style.setProperty('right', '20px', 'important');
        wrap.style.setProperty('bottom', '240px', 'important');
        btn.style.setProperty('position', 'relative', 'important');
        if (sb && !btn.querySelector('.demo-chat-badge')) {
          let b = document.createElement('span');
          b.className = 'demo-chat-badge';
          b.innerText = '1';
          b.style.cssText = 'position:absolute;top:-4px;right:-4px;background:#DC2626;color:#fff;font-size:11px;font-weight:800;min-width:19px;height:19px;border-radius:50%;display:flex;align-items:center;justify-content:center;border:2px solid #fff;';
          btn.appendChild(b);
        }
      }
    }, showBadge);
  };

  // 1. ПК (1366x900)
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 }, ignoreHTTPSErrors: true });
  const page = await ctx.newPage();

  await page.goto(BASE + '/?demo_showcase=1', { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await cleanOverlays(page, true);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/01_pc_home.png' });

  const firstHref = await page.locator('a.prod-link').first().getAttribute('href');
  await page.goto(BASE + (firstHref || '/product/1'), { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/02_pc_product_chat.png' });

  await page.goto(BASE + '/cart?demo_cart=1', { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/03_pc_cart.png' });

  await page.goto(BASE + '/farmers', { waitUntil: 'networkidle' });
  await page.waitForTimeout(400);
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/08_pc_farmers.png' });

  // Скриншот сгенерированного PDF-каталога (/catalog.pdf) через конвертацию 1-й страницы в PNG
  execSync(`curl -sk "${BASE}/catalog.pdf" -o /tmp/cat_shot.pdf && pdftoppm -png -r 130 -f 1 -l 1 /tmp/cat_shot.pdf /tmp/cat_page && mv /tmp/cat_page-1.png docs/screenshots/09_pc_catalog_pdf.png`);

  // Авторизация администратора для скриншотов /owner
  const ua = await page.evaluate(() => navigator.userAgent);
  const admCookie = execSync(
    'docker compose exec -T -e UA web python3 -c "import os; from security import sign_session; print(sign_session(\'admin\', os.environ[\'UA\']))"',
    { env: { ...process.env, UA: ua } }
  ).toString().trim();

  await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
  await page.locator('main form input[type="text"]').first().fill('admin', { timeout: 2000 }).catch(() => {});
  await page.locator('main form input[type="password"]').first().fill('••••••••••••', { timeout: 2000 }).catch(() => {});
  await page.locator('input[name*="otp"], input[name*="code"]').first().fill('482915', { timeout: 2000 }).catch(() => {});
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/04_pc_2fa.png' });

  await ctx.addCookies([{ name: 'user', value: admCookie, url: BASE }]);

  await page.goto(BASE + '/owner?tab=chats', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/05_pc_adm_chats.png' });

  await page.goto(BASE + '/owner?tab=orders', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await cleanOverlays(page);
  await page.screenshot({ clip: { x: 0, y: 0, width: 1366, height: 1120 }, path: 'docs/screenshots/06_pc_adm_orders.png' });

  await page.goto(BASE + '/owner?tab=stock', { waitUntil: 'networkidle' });
  await page.waitForTimeout(300);
  await cleanOverlays(page);
  await page.screenshot({ fullPage: true, path: 'docs/screenshots/07_pc_adm_stock.png' });

  // 2. Мобильная версия (390x920, полный захват с подвалом)
  const mctx = await browser.newContext({ viewport: { width: 390, height: 920 }, isMobile: true, ignoreHTTPSErrors: true });
  const mpage = await mctx.newPage();

  await mpage.goto(BASE + '/?demo_showcase=1', { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(500);
  await cleanOverlays(mpage, true);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/01_mob_home_v2.png' });

  await mpage.goto(BASE + (firstHref || '/product/1'), { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await cleanOverlays(mpage);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/02_mob_product_chat.png' });

  await mpage.goto(BASE + '/cart?demo_cart=1', { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await cleanOverlays(mpage);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/03_mob_cart.png' });

  await mpage.goto(BASE + '/farmers', { waitUntil: 'networkidle' });
  await mpage.waitForTimeout(400);
  await cleanOverlays(mpage);
  await mpage.screenshot({ fullPage: true, path: 'docs/screenshots/04_mob_farmers.png' });

  await browser.close();
  console.log('ALL_12_SCREENSHOTS_CAPTURED_OK');
})();
