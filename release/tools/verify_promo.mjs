// 展示页浏览器检查。用法：node verify_promo.mjs <index.html> <输出目录>
// 需要环境变量 PLAYWRIGHT_MODULE（playwright 的 index.mjs 路径）；CHROME_PATH 可选，指定本机 Chrome。
// 写出 <输出目录>/checks.json 与各宽度截图；任一检查失败时退出码为 1。
import fs from 'node:fs';
import {verifyEvent} from './verify_event.mjs';
import {verifyResearch} from './verify_research.mjs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [, , pagePath, outDir] = process.argv;
if (!pagePath || !outDir || !process.env.PLAYWRIGHT_MODULE) {
  console.error('用法：PLAYWRIGHT_MODULE=<playwright/index.mjs> node verify_promo.mjs <index.html> <输出目录>');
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
const current = page => page.locator('#mdbody .md-card .pid').innerText();
const rows = page => page.locator('.md-row');

for (const [width, height] of [[1440, 1000], [768, 1024], [390, 844]]) {
  const page = await browser.newPage({viewport: {width, height}});
  page.on('pageerror', e => errors.push(`${width}: ${e.message}`));
  await page.emulateMedia({reducedMotion: 'reduce', colorScheme: 'light'});
  await page.goto(url);
  if (width === 1440) {
    await page.screenshot({path: path.join(outDir, 'hero-1440.png'), fullPage: false});
  }
  check(`${width} 无横向滚动`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await verifyEvent(page, check);
  const ids = await rows(page).evaluateAll(rs => rs.map(r => r.dataset.id));
  const total = await page.evaluate(() => JSON.parse(document.getElementById('data').textContent).length);
  check(`${width} 列表列出全部 ${total} 题且不重复`, total >= 84 && ids.length === total && new Set(ids).size === total);
  await rows(page).nth(1).click();
  await page.waitForTimeout(300);
  check(`${width} 点题目后详情显示该题`, (await current(page)) === ids[1]);
  if (width < 980) {
    check(`${width} 手机端详情以全屏面板弹出`, (await page.locator('#mddetail.sheet-open').count()) === 1);
    await page.screenshot({path: path.join(outDir, `sheet-${width}.png`)});
    await page.locator('#mdclose').click();
    await page.waitForTimeout(300);
    check(`${width} 「返回列表」关闭面板`, (await page.locator('#mddetail.sheet-open').count()) === 0);
  }
  check(`${width} 打开详情后仍无横向滚动`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.screenshot({path: path.join(outDir, `page-${width}.png`), fullPage: false});
  await page.close();
}

const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
page.on('pageerror', e => errors.push(`interact: ${e.message}`));
await page.emulateMedia({reducedMotion: 'reduce', colorScheme: 'light'});
await page.goto(url);
const data = await page.evaluate(() => JSON.parse(document.getElementById('data').textContent));
const tally = key => Object.entries(data.reduce((c, p) => { const k = key(p); c[k] = (c[k] || 0) + 1; return c; }, {}));

// 领域筛选
for (const [domain, n] of tally(p => p.area)) {
  await page.locator(`[data-domain="${domain}"]`).click();
  check(`筛选 ${domain} 得到 ${n} 题`, (await rows(page).count()) === n);
}
await page.locator('[data-domain="all"]').click();

// 8 类量子方法族筛选与全文检索零漏检
const allMethods = [...new Set(data.flatMap(p => p.track.methods || []))];
check('覆盖全部 8 类量子方法族按钮', allMethods.length === 8);
for (const m of allMethods) {
  const expected = data.filter(p => (p.track.methods || []).includes(m)).length;
  await page.locator(`[data-method-filter="${m}"]`).click();
  check(`方法族筛选 ${m} 得到 ${expected} 题`, (await rows(page).count()) === expected);
}
await page.locator('[data-method-filter="all"]').click();

for (const kw of ['VQE', 'QPE', 'SQD', '动力学', '振幅估计', '量子退火', '量子化学']) {
  await page.locator('#q').fill(kw);
  const shown = new Set(await rows(page).evaluateAll(rs => rs.map(r => r.dataset.id)));
  const shouldInclude = data
    .filter(p => (p.track.methods || []).some(m => m.includes(kw)) || (p.track.background || '').includes(kw))
    .map(p => p.id);
  check(`搜索 "${kw}" 不漏掉任何带该标签的题目（≥${shouldInclude.length} 题）`, shouldInclude.length > 0 && shouldInclude.every(id => shown.has(id)));
}
await page.locator('#q').fill('');

// 难度与背景筛选
await verifyResearch(page, data, check, false);
const levelOf = Object.fromEntries(data.map(p => [p.id, p.track.level]));
for (const [level, n] of tally(p => p.track.level)) {
  await page.locator(`[data-level-filter="${level}"]`).click();
  const shown = await rows(page).evaluateAll(rs => rs.map(r => r.dataset.id));
  check(`难度筛选 ${level} 得到 ${n} 题`, shown.length === n && shown.every(id => levelOf[id] === level));
}
await page.locator('[data-level-filter="all"]').click();

for (const [bg, n] of tally(p => p.track.background)) {
  await page.locator(`[data-bg-filter="${bg}"]`).click();
  check(`背景筛选 ${bg} 得到 ${n} 题`, (await rows(page).count()) === n);
}
await page.locator('[data-bg-filter="all"]').click();

// 快捷芯片筛选
await page.locator('[data-chip="starter"]').click();
check('快捷筛选「有 starter」准确', (await rows(page).count()) === data.filter(p => p.track.starter).length);
await page.locator('[data-chip="starter"]').click();

await page.locator('[data-chip="solution"]').click();
check('快捷筛选「有示例解法」准确', (await rows(page).count()) === data.filter(p => p.solutions && p.solutions.length > 0).length);
await page.locator('[data-chip="solution"]').click();

await page.locator('[data-chip="public"]').click();
check('快捷筛选「公开输入」准确', (await rows(page).count()) === data.filter(p => p.reference_input?.kind === 'public').length);
await page.locator('[data-chip="public"]').click();

const warmCount = data.filter(p => p.track.level === '热身').length;
check('列表行标出全部热身题', warmCount > 0 && (await page.locator('.md-lv').evaluateAll(es => es.filter(e => e.textContent === '热身').length)) === warmCount);
check('题板标出全部热身题', (await page.locator('.cell.warm').count()) === warmCount);
check('「从热身题开始」列出全部热身题', (await page.locator('.warm-item').count()) === warmCount);
await page.locator('#onlyref').check();
check('「只看有参照」只列有参照的题', (await rows(page).count()) === data.filter(p => p.has_reference).length);
await page.locator('#onlyref').uncheck();

// ARIA listbox 规范与 roving tabindex
check('ARIA listbox 子元素均为 role=group 且仅单行 tabindex=0', await page.evaluate(() => {
  const lb = document.getElementById('mdlist');
  const groupsOk = [...lb.children].every(c => c.getAttribute('role') === 'group');
  const tabZero = lb.querySelectorAll('.md-row[tabindex="0"]').length;
  return groupsOk && tabZero === 1;
}));

// 搜索框占位符不截断
check('桌面端搜索框宽度充裕无截断', await page.evaluate(() => {
  const input = document.getElementById('q');
  return input.clientWidth >= 260;
}));

// 详情卡逻辑顺序 01 -> 02 -> 03 -> 04 -> 05
await page.locator('#q').fill('M01');
check('搜索 M01 得到 1 题', (await rows(page).count()) === 1);
const card = page.locator('#mdbody .md-card');
check('详情五段按 01→02→03→04→05 逻辑顺序排列', await card.evaluate(el => {
  const idxs = [...el.querySelectorAll('.idx')].map(s => s.textContent.trim());
  return JSON.stringify(idxs) === JSON.stringify(['01', '02', '03', '04', '05']);
}));
check('详情显示量子方法徽章与基准输入', (await card.locator('.mchip').count()) >= 1 && (await card.locator('[data-list="inputs"] li').count()) >= 1);
check('详情显示 5 条验收标准与现有参照', (await card.locator('.criteria li').count()) === 5 && await card.locator('.reftitle').innerText().then(t => t.length > 4));
check('详情显示难度标签', (await card.locator('.lvl').innerText()) === levelOf['M01']);
check('题目链接指向 GitHub 并预填 issue', await card.evaluate(r => r.querySelector('[data-link="problem"]').href.startsWith('https://github.com/') && decodeURIComponent(r.querySelector('[data-link="issue"]').href).includes('[题目] M01')));
await card.screenshot({path: path.join(outDir, 'detail-1440.png')});
await page.locator('#q').fill('');

await rows(page).first().click();
const first = await current(page);
await page.locator('#mdbody [data-step="1"]').click();
const second = await current(page);
check('「下一题」切到下一道', second !== first && second === await rows(page).nth(1).getAttribute('data-id'));
await page.evaluate(() => document.activeElement?.blur());
await page.keyboard.press('ArrowUp');
check('键盘 ↑ 切回上一道', (await current(page)) === first);
check('所有链接都是页内锚点或 https 外链（不依赖本地文件）', await page.evaluate(() => [...document.querySelectorAll('a[href]')].every(a => { const h = a.getAttribute('href'); return h.startsWith('#') || h.startsWith('https://'); })));
check('顶栏含 Showcase 互链', await page.evaluate(() => [...document.querySelectorAll('header a[href]')].some(a => a.href.includes('/showcase/'))));
check('题板格数等于题目数', (await page.locator('.cell').count()) === data.length);
await page.locator('.cell[data-open="M01"]').click();
await page.waitForTimeout(300);
check('点题板格子打开对应题目并滚到题库', (await current(page)) === 'M01' && await page.evaluate(() => { const t = document.getElementById('problems').getBoundingClientRect().top; return t > -200 && t < innerHeight; }));
await page.locator('.stake[data-open="B01"]').click();
await page.waitForTimeout(250);
check('「为什么值得做」可直达对应题目', (await current(page)) === 'B01');
await page.locator('[data-level-filter="前沿"]').click();
await page.locator('.warm-item[data-open="B16"]').click();
await page.waitForTimeout(250);
check('热身题列表可直达题目，并清除难度筛选', (await current(page)) === 'B16' && (await page.locator('[data-level-filter="all"]').getAttribute('aria-pressed')) === 'true');
check('B16 详情里同时给出 starter、示例解法与小任务链接', await card.evaluate(r => {
  const hrefs = [...r.querySelectorAll('a[href]')].map(a => a.href);
  return hrefs.some(h => h.endsWith('/tree/main/starters/B16'))
    && hrefs.some(h => h.includes('/solutions/B16'))
    && hrefs.some(h => h.includes('/milestones/B16-'));
}));
await page.locator('#q').fill('不存在的题目xyz');
check('无结果时显示空状态', (await page.locator('#mdlist .empty').count()) === 1);
await page.locator('#q').fill('');
check('清空搜索后详情恢复显示', (await page.locator('#mdbody .md-card').count()) === 1);

const toc = page.locator('#sidenav');
check('侧边目录覆盖所有章节', await toc.locator('ol a').evaluateAll(as => as.every(a => document.getElementById(a.getAttribute('href').slice(1)))) && (await toc.locator('ol a').count()) >= 7);
await toc.locator('.sn-toggle').click();
check('目录按钮展开目录', (await page.locator('#sidenav.open').count()) === 1);
await toc.locator('ol a[href="#join"]').click();
await page.waitForTimeout(350);
check('点目录项跳到对应章节并收起', (await page.locator('#sidenav.open').count()) === 0 && await page.evaluate(() => { const t = document.getElementById('join').getBoundingClientRect().top; return t >= -10 && t < innerHeight / 2; }));

// WCAG AA 对比度计算校验（亮色与手动切换暗色）
const checkContrast = () => page.evaluate(() => {
  const parse = s => {
    const c = document.createElement('canvas'); c.width = c.height = 1;
    const ctx = c.getContext('2d'); ctx.fillStyle = s; ctx.fillRect(0, 0, 1, 1);
    const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
    const lin = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  };
  const ratio = (a, b) => { const l1 = parse(a), l2 = parse(b); return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05); };
  const cs = getComputedStyle(document.documentElement);
  const r1 = ratio(cs.getPropertyValue('--faint').trim(), cs.getPropertyValue('--canvas').trim());
  const r2 = ratio(cs.getPropertyValue('--faint').trim(), cs.getPropertyValue('--surface').trim());
  const r3 = ratio(cs.getPropertyValue('--on-deep-faint').trim(), cs.getPropertyValue('--deep').trim());
  return Math.min(r1, r2, r3);
});
check('亮色模式辅助文字对比度 ≥ 4.5:1（WCAG AA）', (await checkContrast()) >= 4.5);

// 顶栏手动主题切换按钮验证
const light = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
await page.locator('#theme-toggle').click();
const dark = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
check('顶栏主题切换按钮可切换深色背景', light !== dark && (await page.evaluate(() => document.documentElement.dataset.theme)) === 'dark');
check('暗色模式辅助文字对比度 ≥ 4.5:1（WCAG AA）', (await checkContrast()) >= 4.5);
await page.evaluate(() => document.getElementById('problems').scrollIntoView());
await page.screenshot({path: path.join(outDir, 'dark-1440.png')});
await page.locator('#theme-toggle').click();
check('再次点击主题按钮切回浅色', (await page.evaluate(() => getComputedStyle(document.body).backgroundColor)) === light);
await page.close();

const deep = await browser.newPage({viewport: {width: 1600, height: 1000}});
deep.on('pageerror', e => errors.push(`deep: ${e.message}`));
await deep.emulateMedia({reducedMotion: 'reduce', colorScheme: 'light'});
await deep.goto(url + '#p-F16');
await deep.waitForTimeout(300);
check('深链 #p-F16 直接打开该题', (await current(deep)) === 'F16');
check('深链打开的题在列表里可见', await deep.evaluate(() => { const r = document.getElementById('row-F16').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }));
check('宽屏侧边目录常驻且不出按钮', await deep.locator('#sidenav .sn-toggle').isHidden() && await deep.locator('#sidenav nav').isVisible());
await deep.screenshot({path: path.join(outDir, 'wide-1600.png')});
await deep.close();
await browser.close();

check('无 JS 错误', errors.length === 0);
fs.writeFileSync(path.join(outDir, 'checks.json'), JSON.stringify({checks, errors}, null, 2));
console.log(JSON.stringify({passed: checks.filter(c => c.pass).length, total: checks.length, errors}));
if (checks.some(c => !c.pass)) process.exitCode = 1;
