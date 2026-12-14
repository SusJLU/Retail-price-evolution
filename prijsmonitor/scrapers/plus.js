// Plus: https://www.plus.nl/producten/vlees-kip
// plus.nl is een client-side (OutSystems) app: zonder browser staat er geen productdata in de HTML.
// Werkwijze: open de categoriepagina in een headless browser, neem het verzoek over dat de pagina
// zelf doet (DataActionGetProductListAndCategoryInfo) en vraag daarmee pagina 1..N op.
// Gebruik: node plus.js <uitvoer.json>
const { chromium } = require('playwright');
const fs = require('fs');

const CATEGORY_URL = 'https://www.plus.nl/producten/vlees-kip';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const out = process.argv[2] || 'plus.json';
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ locale: 'nl-NL', viewport: { width: 1366, height: 900 } });
  const page = await ctx.newPage();
  let captured = null;
  page.on('request', (r) => {
    if (!captured && r.url().includes('DataActionGetProductListAndCategoryInfo')) {
      captured = { url: r.url(), headers: r.headers(), body: r.postData() };
    }
  });
  await page.goto(CATEGORY_URL, { waitUntil: 'domcontentloaded', timeout: 60000 });
  for (let i = 0; i < 30 && !captured; i++) await sleep(1000);
  if (!captured) {
    console.error('plus: productlijst-verzoek niet gevonden');
    fs.writeFileSync(out, JSON.stringify({ error: 'no request captured', products: [] }));
    await browser.close();
    process.exit(2);
  }
  const keep = ['x-csrftoken', 'outsystems-locale', 'content-type', 'accept'];
  const headers = Object.fromEntries(Object.entries(captured.headers).filter(([k]) => keep.includes(k)));
  const base = JSON.parse(captured.body);

  const fetchPage = async (n) => {
    const body = JSON.parse(JSON.stringify(base));
    body.screenData.variables.PageNumber = n;
    if ('URLPageNumber' in body.screenData.variables) body.screenData.variables.URLPageNumber = n;
    return page.evaluate(async ({ url, headers, body }) => {
      const r = await fetch(url, { method: 'POST', headers, body: JSON.stringify(body), credentials: 'include' });
      return { status: r.status, json: await r.json().catch(() => null) };
    }, { url: captured.url, headers, body });
  };

  const products = {};
  let total = null, totalItems = null;
  for (let n = 1; n <= (total || 1) && n <= 200; n++) {
    let res = null;
    for (let t = 0; t < 3; t++) {
      res = await fetchPage(n);
      if (res.status === 200 && res.json && res.json.data) break;
      await sleep(2000 * (t + 1));
    }
    if (!res || !res.json || !res.json.data) { console.error('plus: pagina', n, 'mislukt', res && res.status); continue; }
    const d = res.json.data;
    total = d.TotalPages || total || 1;
    totalItems = d.TotalNumberItems || totalItems;
    for (const it of (d.ProductList && d.ProductList.List) || []) {
      const p = it.PLP_Str || it;
      if (p.SKU && !products[p.SKU]) products[p.SKU] = p;
    }
    await sleep(700);
  }
  const list = Object.values(products);
  fs.writeFileSync(out, JSON.stringify({ url: CATEGORY_URL, pages: total, total_items: totalItems, products: list }));
  console.error(`plus: ${list.length} producten (${totalItems} volgens site), ${total} pagina's`);
  await browser.close();
})().catch((e) => { console.error('plus: fout', e.message); process.exit(1); });
