// Automatic checks for the styling pass (#117): markup the app needs, focus styles,
// a narrow-screen media query and no resources from the internet.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';

const root = new URL('../', import.meta.url);
const read = (path) => readFileSync(new URL(path, root), 'utf8');

// All CSS rules as { selectors: [...], body } (comments removed; nested @media rules included).
function cssRules(css) {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, '');
  return [...clean.matchAll(/([^{}@]+)\{([^{}]*)\}/g)].map(([, selectors, body]) => ({
    selectors: selectors.split(',').map((s) => s.trim()),
    body,
  }));
}

// Every .html and .css file in mybudget/, except third-party files in vendor/.
function ownFiles(dir = '') {
  return readdirSync(new URL(dir || '.', root), { withFileTypes: true }).flatMap((entry) => {
    const path = `${dir}${entry.name}`;
    if (entry.isDirectory()) {
      return ['vendor', 'node_modules'].includes(entry.name) ? [] : ownFiles(`${path}/`);
    }
    return /\.(html|css)$/.test(entry.name) ? [path] : [];
  });
}

test('AC1: every element id used by app.js exists in index.html', () => {
  const app = read('js/app.js');
  const html = read('index.html');
  const ids = new Set([...app.matchAll(/getElementById\('([^']+)'\)/g)].map((m) => m[1]));
  assert.ok(ids.size > 20, 'expected app.js to look up many elements by id');
  const missing = [...ids].filter((id) => !html.includes(`id="${id}"`));
  assert.deepEqual(missing, []);
});

test('AC1: the sidebar still has the four navigation links', () => {
  const html = read('index.html');
  const nav = html.match(/<nav class="sidebar">([\s\S]*?)<\/nav>/);
  assert.ok(nav, 'index.html has <nav class="sidebar">');
  const links = [...nav[1].matchAll(/<a href="#([^"]+)" data-section="([^"]+)">([^<]+)<\/a>/g)]
    .map(([, href, section, text]) => ({ href, section, text }));
  assert.deepEqual(links.map((l) => l.text), ['Dashboard', 'Indtægter', 'Udgifter', 'Kategorier']);
  for (const link of links) {
    assert.equal(link.href, link.section);
    assert.match(html, new RegExp(`<section id="${link.section}"`));
  }
});

test('AC2: links, buttons, inputs and selects have a visible :focus-visible style', () => {
  const rules = cssRules(read('css/style.css'));
  for (const element of ['a', 'button', 'input', 'select']) {
    const rule = rules.find((r) => r.selectors.some((s) => s === `${element}:focus-visible`
      || s === ':focus-visible' || s === '*:focus-visible'));
    assert.ok(rule, `no :focus-visible rule for ${element}`);
    const outline = rule.body.match(/outline\s*:\s*([^;]+)/);
    const shadow = rule.body.match(/box-shadow\s*:\s*([^;]+)/);
    const visible = (outline && !/^(none|0)\b/.test(outline[1].trim()))
      || (shadow && !/^none\b/.test(shadow[1].trim()));
    assert.ok(visible, `the :focus-visible rule for ${element} has no visible outline or box-shadow`);
  }
});

test('AC3: the CSS has a media query for narrow screens (max-width 600px or less)', () => {
  const css = read('css/style.css');
  const widths = [...css.matchAll(/@media[^{]*max-width\s*:\s*(\d+(?:\.\d+)?)(px|rem|em)/g)]
    .map(([, value, unit]) => Number(value) * (unit === 'px' ? 1 : 16));
  assert.ok(widths.some((w) => w <= 600), `no max-width media query <= 600px (found ${widths})`);
});

test('AC4: no HTML or CSS file loads anything from the internet', () => {
  const files = ownFiles();
  assert.ok(files.includes('index.html') && files.includes('css/style.css'));
  for (const file of files) {
    const text = read(file);
    assert.doesNotMatch(text, /https?:\/\//i, `${file} has an http(s) URL`);
    assert.doesNotMatch(text, /(src|href)\s*=\s*["']\/\//i, `${file} has a protocol-relative URL`);
    assert.doesNotMatch(text, /url\(\s*["']?\/\//i, `${file} has a protocol-relative url()`);
    assert.doesNotMatch(text, /@import|@font-face/i, `${file} imports CSS or fonts`);
  }
});
