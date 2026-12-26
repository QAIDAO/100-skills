// Exercise the same two-step route on both catalogs without contacting GitHub.
export async function verifyEvent(page, check) {
  const event = page.locator('#pilot');
  await page.locator('.hero a[href="#pilot"]').press('Enter');
  await page.waitForURL('**#pilot');
  const cards = await event.locator('.event-cards a').evaluateAll(as => as.map(a => a.pathname.split('/').pop()));
  check('按投入列出四张任务卡', cards.join(',') === 'C07-M02.md,C07-M03.md,B16-M02.md,B22-M01.md');
  const paths = await event.locator('.event-actions a').evaluateAll(as => as.map(a => a.href));
  for (const path of ['starters/FIRST-30-MIN.md', 'issues/new?template=reproduction.yml',
    'starters/REPORT.md', 'milestones/REVIEW.md', 'milestones/PILOT.md']) {
    check('活动直达 ' + path, paths.some(href => href.startsWith('https://github.com/QAIDAO/100-skills/') && href.endsWith(path)));
  }
  const start = event.locator('summary').first();
  await start.press('Enter');
  check('键盘展开题面检查命令', await event.locator('code').isVisible() &&
    (await event.locator('code').textContent()) === 'python3 -I -B release/tools/build_problems.py --check');
  await event.locator('.event-queue summary').press('Enter');
  const data = await page.evaluate(() => JSON.parse(document.querySelector('#case-data, #data').textContent));
  const pending = data.flatMap(p => p.solutions.filter(s => ['unreviewed', 'reviewed'].includes(s.status)));
  check('待复现列表和审核状态一致', await event.locator('.event-queue li').count() === pending.length);
  check('展开活动无横向溢出', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await event.locator('.event-queue summary').press('Enter');
  await start.press('Enter');
}
