// Exercise real DOM filtering, DOI links and input-only research questions on both pages.
export async function verifyResearch(page, data, check, gallery) {
  const filter = page.locator('#research-filter');
  const extensionButton = page.locator('[data-chip="extension"]');
  const search = page.locator(gallery ? '#search' : '#q');
  const count = async () => gallery
    ? Number((await page.locator('#result-info').innerText()).match(/找到 (\d+)/)[1])
    : page.locator('#mdlist .md-row').count();
  const all = data.filter(c => c.research);
  check('研究题逐题区分新检验与论文支持', all.length > 0 &&
    all.every(c => c.research.paper.supports && c.research.test && c.research.gap));
  check('研究题不嵌入试算值、历史计算报告或求解命令', all.length === 97 &&
    all.every(c => !c.reference && !c.research.pilot && !c.research.command && !c.research.challenge &&
      !(c.research.extension && ('result' in c.research.extension || 'checks' in c.research.extension))));
  for (const key of ['研究题', '生物医药', '材料计算', '直接延伸', '方法迁移']) {
    const expected = all.filter(({research:r}) => ['研究题', r.application, r.relation].includes(key));
    if (!expected.length) {
      check(key + '空分类不占用入口', await filter.locator('option[value="' + key + '"]').count() === 0);
      continue;
    }
    await filter.selectOption(key);
    check(key + '专题计数', await count() === expected.length);
    await extensionButton.click();
    check(key + '叠加选做题', await count() === expected.filter(c => c.research.extension).length);
    await extensionButton.click();
  }
  await filter.selectOption('');
  const {paper, size, setup, test, extension} = data.find(c => c.id === 'M06').research;
  await search.fill(size);
  check('用计算规模找到指定题目', await count() === 1);
  await search.fill(paper.doi);
  check('用正式 DOI 找到关联的所有题', await count() === all.filter(c => c.research.paper.doi === paper.doi).length);
  await search.fill('M06');
  if (gallery) await page.locator('.catalog-card[data-case="M06"]').click();
  const box = page.locator(gallery ? '#dialog-body .research-note' : '#mdbody .research-note');
  const content = await box.innerText();
  check('详情显示规模、输入、留出条件、链接及选做题', content.includes(size) && content.includes(setup) && content.includes(test) &&
    (await box.locator('a').first().getAttribute('href')) === paper.url &&
    content.includes(extension.protocol) && await box.locator('code').count() === 0);
  check('正文页码指向核对的论文版本', content.includes(paper.locator) &&
    (await box.locator('a.study-version').getAttribute('href')) === paper.evidence_url);
  check('计算数据来源与论文链接分开', content.includes(extension.data_source.label) &&
    (await box.locator('a').last().getAttribute('href')) === extension.data_source.url);
  if (gallery) {
    await page.keyboard.press('Escape');
    // The dialog close handler restores focus before the next search.
    await page.waitForFunction(() => !location.hash.startsWith('#case-'));
  }
  await search.fill('B32');
  if (gallery) await page.locator('.catalog-card[data-case="B32"]').click();
  const paired = all.find(c => c.id === 'B32').research;
  const proof = await box.innerText();
  check('选做题保留问题、试验条件和计算要求', proof.includes(paired.extension.title) &&
    proof.includes(paired.extension.protocol) && proof.includes(paired.setup) && !proof.includes('本地 CPU 结果'));
  if (gallery) {
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !location.hash.startsWith('#case-'));
  }
  await search.fill('');
  const reset = await count();
  check('研究筛选可完整复位，找到 ' + reset + ' 题', reset === data.length);
}
