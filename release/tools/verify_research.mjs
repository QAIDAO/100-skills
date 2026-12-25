// Exercise real DOM filtering, DOI links and reproducible commands on both pages.
export async function verifyResearch(page, data, check, gallery) {
  const filter = page.locator('#research-filter');
  const pilot = page.locator('[data-chip="pilot"]');
  const search = page.locator(gallery ? '#search' : '#q');
  const count = async () => gallery
    ? Number((await page.locator('#result-info').innerText()).match(/找到 (\d+)/)[1])
    : page.locator('#mdlist .md-row').count();
  const all = data.filter(c => c.research);
  check('研究题逐题区分新检验与论文支持', all.length > 0 &&
    all.every(c => c.research.paper.supports && c.research.test && c.research.gap));
  for (const key of ['研究题', '生物医药', '材料计算', '直接延伸', '方法迁移']) {
    const expected = all.filter(c => ['研究题', c.research.application, c.research.relation].includes(key));
    await filter.selectOption(key);
    check(key + '专题计数', await count() === expected.length);
    await pilot.click();
    check(key + '叠加本地校准', await count() === expected.filter(c => c.research.pilot).length);
    await pilot.click();
  }
  await filter.selectOption('');
  const {paper, size, setup, test, command} = data.find(c => c.id === 'M06').research;
  await search.fill(size);
  check('用计算规模找到指定题目', await count() === 1);
  await search.fill(paper.doi);
  check('用正式 DOI 找到关联的所有题', await count() === all.filter(c => c.research.paper.doi === paper.doi).length);
  await search.fill('M06');
  if (gallery) await page.locator('.catalog-card[data-case="M06"]').click();
  const box = page.locator(gallery ? '#dialog-body .research-note' : '#mdbody .research-note');
  const content = await box.innerText();
  check('详情显示规模、输入、留出条件、链接及复算命令', content.includes(size) && content.includes(setup) && content.includes(test) &&
    (await box.locator('a').first().getAttribute('href')) === paper.url &&
    (await box.locator('code').textContent()) === command);
  check('正文页码指向核对的论文版本', content.includes(paper.locator) &&
    (await box.locator('a').last().getAttribute('href')) === paper.evidence_url);
  if (gallery) {
    await page.keyboard.press('Escape');
    // The dialog close handler restores focus before the next search.
    await page.waitForFunction(() => !location.hash.startsWith('#case-'));
  }
  await search.fill('');
  const reset = await count();
  check('研究筛选可完整复位，找到 ' + reset + ' 题', reset === data.length);
}
