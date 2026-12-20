// Run with Playwright available in Node's module path and Chrome installed.
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function render() {
  const browser = await chromium.launch({channel: 'chrome', headless: true});
  try {
    const page = await browser.newPage();
    await page.emulateMedia({media: 'print'});
    await page.goto(pathToFileURL(path.join(__dirname, 'report.html')).href);
    const results = await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all(Array.from(document.images, image => image.decode()));
      return Array.from(document.querySelectorAll('article'), (sheet, index) => {
        const footer = sheet.querySelector('footer').getBoundingClientRect();
        const content = sheet.querySelector('main').getBoundingClientRect();
        const wide = Array.from(sheet.querySelectorAll('main *')).filter(element =>
          element.getBoundingClientRect().right > content.right + 1);
        return {page: index + 1, gapMm: +((footer.top - content.bottom) * 25.4 / 96).toFixed(1),
          sheetMm: +(sheet.offsetHeight * 25.4 / 96).toFixed(1), wide: wide.length};
      });
    });
    console.table(results);
    if (results.length !== 12 || results.some(r => r.sheetMm > 297.1 || r.gapMm < 2 || r.wide)) {
      throw Error('Check sheet size, content width or footer clearance before export.');
    }
    await page.pdf({path: path.resolve(process.argv[2] || path.join(__dirname, 'preview.pdf')),
      printBackground: true, preferCSSPageSize: true, tagged: true, outline: true});
  } finally {
    await browser.close();
  }
}
render().catch(error => { console.error(error); process.exitCode = 1; });
