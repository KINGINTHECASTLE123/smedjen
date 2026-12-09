import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');

test('index.html loads the stylesheet and the app module', () => {
  const html = read('index.html');
  assert.match(html, /<link rel="stylesheet" href="css\/style\.css">/);
  assert.match(html, /<script type="module" src="js\/app\.js"><\/script>/);
});

test('package.json makes .js files ES modules and has no dependencies', () => {
  const pkg = JSON.parse(read('package.json'));
  assert.equal(pkg.type, 'module');
  assert.equal(pkg.dependencies, undefined);
  assert.equal(pkg.devDependencies, undefined);
});
