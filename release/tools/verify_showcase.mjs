// 图文展示页（Showcase）浏览器检查。用法：node verify_showcase.mjs <showcase/index.html> <输出目录>
// 需要环境变量 PLAYWRIGHT_MODULE；CHROME_PATH 可选。写出 <输出目录>/checks.json 与亮/暗色多视口截图。
import fs from 'node:fs';
import {verifyEvent} from './verify_event.mjs';
import {verifyResearch} from './verify_research.mjs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [, , pagePath, outDir] = process.argv;
if (!pagePath || !outDir || !process.env.PLAYWRIGHT_MODULE) {
  console.error('用法：PLAYWRIGHT_MODULE=<playwright/index.mjs> node verify_showcase.mjs <index.html> <输出目录>');
  process.exit(2);
}
const {chromium} = await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE).href);
fs.mkdirSync(outDir, {recursive: true});
const browser = await chromium.launch({
  headless: true,
  ...(process.env.CHROME_PATH ? {executablePath: process.env.CHROME_PATH} : {}),
});
const checks = [];
const errors = [];
const check = (name, pass) => {
  checks.push({name, pass: Boolean(pass)});
  if (!pass) console.error('FAIL:', name);
};
const url = pathToFileURL(path.resolve(pagePath)).href;

const page = await browser.newPage({viewport: {width: 1440, height: 1000}, deviceScaleFactor: 1});
page.on('pageerror', e => errors.push(`1440: ${e.message}`));
await page.emulateMedia({reducedMotion: 'reduce', colorScheme: 'light'});
await page.goto(url);

const rawHtml = fs.readFileSync(pagePath, 'utf8');
check('不含私有路径引用（tasks/、planning/、showcase-2026-10/、飞书）', !/(tasks\/|planning\/|showcase-2026-10|飞书)/.test(rawHtml));
check('不含退役 QML 题号（B09、C11、C12 及独立题号 B12）', !/\b(B09|C11|C12)\b/.test(rawHtml) && !/"id":\s*"B12"/.test(rawHtml));

const data = await page.evaluate(() => JSON.parse(document.getElementById('case-data').textContent));
check('内嵌 100 道不重复开放题', data.length === 100 && new Set(data.map(c => c.id)).size === 100);
check('1440 桌面端无横向滚动', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
await page.screenshot({path: path.join(outDir, 'desktop-light.png')});

await verifyEvent(page, check);

// 检查机制图外置 SVG 实际加载成功
await page.evaluate(() => document.getElementById('atlas').scrollIntoView());
await page.waitForTimeout(250);
check('首屏卡片外置 SVG 机制图全部加载成功', await page.evaluate(() => {
  const imgs = [...document.querySelectorAll('.catalog-card img')];
  return imgs.length > 0 && imgs.every(img => img.complete && img.naturalWidth > 0);
}));
await page.screenshot({path: path.join(outDir, 'cards-light.png')});

// 4 大领域筛选
const byArea = data.reduce((m, c) => ((m[c.area] = (m[c.area] || 0) + 1), m), {});
for (const [area, n] of Object.entries(byArea)) {
  await page.locator(`[data-area="${area}"]`).click();
  check(`领域筛选 ${area} 显示 ${n} 道`, await page.locator('#result-info').innerText().then(t => t.includes(`找到 ${n} 道`)));
}
await page.locator('[data-area="all"]').click();

// 8 类量子方法族筛选
const allMethods = [...new Set(data.flatMap(c => c.track?.methods || []))];
check('覆盖全部 8 类量子方法族筛选器', allMethods.length === 8);
for (const m of allMethods) {
  const n = data.filter(c => (c.track?.methods || []).includes(m)).length;
  await page.locator(`[data-method="${m}"]`).click();
  check(`方法族筛选 ${m} 显示 ${n} 道`, await page.locator('#result-info').innerText().then(t => t.includes(`找到 ${n} 道`)));
}
await page.locator('[data-method="all"]').click();

// 搜索与展开全部 100 题
await verifyResearch(page, data, check, true);
await page.locator('#search').fill('M01');
check('搜索 M01 精确得到 1 张卡片', (await page.locator('.catalog-card').count()) === 1);
await page.locator('.catalog-card').first().click();
check('案例弹窗含公开 PROBLEM.md 与开放题库互链', await page.locator('#dialog-body').evaluate(el => {
  const hrefs = [...el.querySelectorAll('a[href]')].map(a => a.href);
  return hrefs.some(h => h.endsWith('/problems/applied-materials/M01/PROBLEM.md'))
    && hrefs.some(h => h.includes('qaidao.github.io/100-skills/#p-M01'));
}));
await page.locator('[data-visual="M01"]').click();
check('机制图支持展开完整视图', (await page.locator('[data-visual="M01"]').getAttribute('aria-expanded')) === 'true');
await page.locator('dialog').screenshot({path: path.join(outDir, 'dialog-light.png')});
await page.keyboard.press('Escape');
await page.waitForFunction(() => !location.hash.startsWith('#case-'));
check('Escape 关闭弹窗并归还焦点', await page.evaluate(() => !document.querySelector('dialog').open));
await page.locator('#search').fill('');

while (await page.locator('#more').isVisible()) await page.locator('#more').click();
check('展开后可浏览全部 100 张卡片', (await page.locator('.catalog-card').count()) === 100);

// 能力选项卡与场景交互
await page.locator('#tab1').click();
check('能力选项卡切换正常', await page.locator('#cap-panel').innerText().then(t => t.includes('让能量差')));
await page.keyboard.press('ArrowRight');
check('能力选项卡键盘方向键切换正常', (await page.locator('#tab2').getAttribute('aria-selected')) === 'true');
for (let i = 0; i < 4; i++) {
  await page.locator(`[data-scene="${i}"]`).click();
  check(`场景入口 ${i + 1} 展示 3 道代表题`, (await page.locator('#scene-detail [data-case]').count()) === 3);
}

// M01 question and submission workflow
await page.locator('#m01-open').click();
check('M01 案例入口展示待解题面及输入', await page.locator('#dialog-body').innerText().then(t =>
  t.includes('对照与留出测试') && t.includes('8e6o') && !t.includes('R152')));
await page.keyboard.press('Escape');
await page.locator('#workflow-open').click();
check('Skill 沉淀弹窗链接公开 skills/README.md', await page.locator('#dialog-body').innerHTML().then(h => h.includes('/skills/README.md')));
await page.keyboard.press('Escape');

// 对比度与深色模式切换
const minContrast = () => page.evaluate(() => {
  const lum = s => {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const ctx = c.getContext('2d'); ctx.fillStyle = s; ctx.fillRect(0, 0, 1, 1);
    const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
    const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  };
  const ratio = (a, b) => { const l1 = lum(a), l2 = lum(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const cs = getComputedStyle(document.documentElement);
  return Math.min(
    ratio(cs.getPropertyValue('--muted').trim(), cs.getPropertyValue('--paper').trim()),
    ratio(cs.getPropertyValue('--muted').trim(), cs.getPropertyValue('--surface').trim()),
    ratio(cs.getPropertyValue('--purple-ink').trim(), cs.getPropertyValue('--paper').trim())
  );
});
check('亮色模式对比度 ≥ 4.5:1（WCAG AA）', (await minContrast()) >= 4.5);

const lightBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
await page.locator('#theme-toggle').click();
const darkBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
check('深色主题切换成功', lightBg !== darkBg && (await page.evaluate(() => document.documentElement.dataset.theme)) === 'dark');
check('暗色模式对比度 ≥ 4.5:1（WCAG AA）', (await minContrast()) >= 4.5);
await page.evaluate(() => scrollTo(0, 0));
await page.screenshot({path: path.join(outDir, 'desktop-dark.png')});
await page.evaluate(() => document.getElementById('atlas').scrollIntoView());
await page.screenshot({path: path.join(outDir, 'cards-dark.png')});

// 平板与移动端响应式及深链验证
await page.setViewportSize({width: 768, height: 1024});
check('768 平板端无横向滚动', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

const mobile = await browser.newPage({viewport: {width: 390, height: 844}, deviceScaleFactor: 2});
mobile.on('pageerror', e => errors.push(`390: ${e.message}`));
await mobile.emulateMedia({reducedMotion: 'reduce', colorScheme: 'light'});
await mobile.goto(url + '#case-B32');
await mobile.waitForTimeout(250);
check('深链 #case-B32 直接打开 B32 详情弹窗', await mobile.locator('#dialog-title').innerText().then(t => t.includes('血蓝蛋白')));
check('390 移动端弹窗适配视口无溢出', await mobile.locator('dialog').evaluate(el => el.getBoundingClientRect().width <= innerWidth && el.scrollWidth <= el.clientWidth + 1));
await mobile.screenshot({path: path.join(outDir, 'mobile-dialog.png')});
await mobile.keyboard.press('Escape');
check('390 移动端页面无横向滚动', await mobile.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
await mobile.evaluate(() => scrollTo(0, 0));
await mobile.screenshot({path: path.join(outDir, 'mobile-light.png')});
await verifyEvent(mobile, check);
await mobile.close();
await page.close();
await browser.close();

check('无 JS 错误', errors.length === 0);
fs.writeFileSync(path.join(outDir, 'checks.json'), JSON.stringify({checks, errors}, null, 2));
console.log(JSON.stringify({passed: checks.filter(c => c.pass).length, total: checks.length, errors}));
if (checks.some(c => !c.pass)) process.exitCode = 1;
