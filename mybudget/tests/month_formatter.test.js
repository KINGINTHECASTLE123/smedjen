import test from 'node:test';
import assert from 'node:assert/strict';
import { formatMonth } from '../js/month_formatter.js';

test("formatMonth returns 'december 2026' for 9. december 2026", () => {
  assert.equal(formatMonth(new Date(2026, 11, 9)), 'december 2026');
});
