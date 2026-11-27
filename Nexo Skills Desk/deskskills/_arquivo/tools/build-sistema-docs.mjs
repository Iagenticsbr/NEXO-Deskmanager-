import fs from 'node:fs';
import path from 'node:path';
import { marked } from 'marked';
import puppeteer from 'puppeteer-core';

const SRC = 'C:/Users/Ronal/OneDrive/Desktop/DeskManager/SISTEMA-NEXO-FLUXOS.md';
const OUT_DIR = 'C:/Users/Ronal/OneDrive/Desktop/DeskManager';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const MERMAID_JS = fs.readFileSync('./node_modules/mermaid/dist/mermaid.min.js', 'utf8');

const md = fs.readFileSync(SRC, 'utf8');

// --- markdown -> html, keeping ```mermaid blocks as <pre class="mermaid">
const renderer = new marked.Renderer();
const origCode = renderer.code.bind(renderer);
renderer.code = function (code, infostring, escaped) {
  const lang = (infostring || '').trim().split(/\s+/)[0];
  if (lang === 'mermaid') {
    let raw = typeof code === 'object' ? code.text : code;
    // print is A4 portrait: force wide left-right flows to top-down so they stay legible
    raw = raw.replace(/^(\s*(?:flowchart|graph))\s+LR\b/m, '$1 TD');
    return `<div class="mermaid-wrap"><pre class="mermaid">${raw
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre></div>`;
  }
  return origCode(code, infostring, escaped);
};
marked.setOptions({ renderer, gfm: true, breaks: false });

// marked v12 passes tokens; use marked.parse which handles both
let bodyHtml = marked.parse(md);

const css = `
  @page { size: A4; margin: 16mm 14mm; }
  * { box-sizing: border-box; }
  body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt;
         line-height: 1.5; color: #1b1b1f; margin: 0; }
  h1 { font-size: 20pt; border-bottom: 3px solid #4b3fb3; padding-bottom: 6px; margin: 0 0 4px; }
  h2 { font-size: 15pt; color: #2c2c6b; border-bottom: 1px solid #d5d5e5; padding-bottom: 3px;
       margin: 22px 0 8px; page-break-after: avoid; }
  h3 { font-size: 12pt; color: #3a3a7a; margin: 16px 0 6px; page-break-after: avoid; }
  p, li { orphans: 2; widows: 2; }
  a { color: #4b3fb3; text-decoration: none; }
  code { font-family: "Consolas", "SF Mono", monospace; font-size: 9pt;
         background: #f0f0f5; padding: 1px 4px; border-radius: 3px; }
  pre { background: #f6f6fa; border: 1px solid #e0e0ec; border-radius: 5px; padding: 10px;
        overflow-x: auto; font-size: 8.5pt; page-break-inside: avoid; }
  pre code { background: none; padding: 0; font-size: 8.5pt; }
  blockquote { border-left: 3px solid #b7b7d8; margin: 8px 0; padding: 2px 12px; color: #45454f;
               background: #fafaff; font-size: 9.5pt; }
  table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 9pt;
          page-break-inside: avoid; }
  th, td { border: 1px solid #d0d0e0; padding: 5px 8px; text-align: left; vertical-align: top; }
  th { background: #ecebf7; }
  tr:nth-child(even) td { background: #f8f8fc; }
  hr { border: none; border-top: 1px solid #d5d5e5; margin: 20px 0; }
  .mermaid-wrap { text-align: center; margin: 12px 0; }
  .mermaid { display: block; width: 100%; }
  .mermaid svg { max-width: 100%; height: auto; display: block; margin: 0 auto; }
  h2 { page-break-before: auto; }
`;

const page = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<title>Nexo / comprAI — Fluxos e Funcionamento do Sistema</title>
<style>${css}</style></head><body>
<main>${bodyHtml}</main>
<script>${MERMAID_JS}</script>
<script>
  (async () => {
    try {
      mermaid.initialize({ startOnLoad: false, theme: 'neutral', securityLevel: 'loose',
        flowchart: { useMaxWidth: true, htmlLabels: true, curve: 'basis' } });
      await mermaid.run({ querySelector: '.mermaid' });
    } catch (e) { document.body.setAttribute('data-mermaid-error', String(e)); }
    window.__renderDone = true;
  })();
</script>
</body></html>`;

const htmlPath = path.join(OUT_DIR, 'SISTEMA-NEXO-FLUXOS.html');
fs.writeFileSync(htmlPath, page, 'utf8');

const browser = await puppeteer.launch({
  executablePath: CHROME,
  headless: 'new',
  args: ['--no-sandbox', '--disable-gpu', '--font-render-hinting=none'],
});
const pg = await browser.newPage();
await pg.goto('file:///' + htmlPath.replace(/\\/g, '/'), { waitUntil: 'networkidle0' });
await pg.waitForFunction('window.__renderDone === true', { timeout: 60000 });
await new Promise(r => setTimeout(r, 800));

const err = await pg.evaluate(() => document.body.getAttribute('data-mermaid-error'));
if (err) console.log('MERMAID WARN:', err);

// PDF
const pdfPath = path.join(OUT_DIR, 'SISTEMA-NEXO-FLUXOS.pdf');
await pg.pdf({
  path: pdfPath, format: 'A4', printBackground: true,
  margin: { top: '16mm', bottom: '16mm', left: '14mm', right: '14mm' },
  displayHeaderFooter: true,
  headerTemplate: '<div></div>',
  footerTemplate: '<div style="font-size:7pt;color:#888;width:100%;text-align:center;">' +
    'Nexo / comprAI — Fluxos do Sistema &nbsp;·&nbsp; pág. <span class="pageNumber"></span> / <span class="totalPages"></span></div>',
});

// Word (.doc): rendered HTML with inline SVG, Word-compatible wrapper
const rendered = await pg.evaluate(() => document.querySelector('main').innerHTML);
const docHtml = `<html xmlns:o="urn:schemas-microsoft-com:office:office"
 xmlns:w="urn:schemas-microsoft-com:office:word" xmlns="http://www.w3.org/TR/REC-html40">
<head><meta charset="utf-8"><title>Nexo / comprAI — Fluxos do Sistema</title>
<!--[if gte mso 9]><xml><w:WordDocument><w:View>Print</w:View><w:Zoom>100</w:Zoom>
</w:WordDocument></xml><![endif]-->
<style>${css}
 @page WordSection1 { size: 595.3pt 841.9pt; margin: 45pt 40pt; }
 div.WordSection1 { page: WordSection1; }
</style></head><body><div class="WordSection1">${rendered}</div></body></html>`;
const docPath = path.join(OUT_DIR, 'SISTEMA-NEXO-FLUXOS.doc');
fs.writeFileSync(docPath, docHtml, 'utf8');

await browser.close();
console.log('OK\n', pdfPath, '\n', docPath, '\n', htmlPath);
