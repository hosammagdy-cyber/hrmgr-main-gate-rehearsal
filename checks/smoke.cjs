'use strict';
const {readFileSync} = require('node:fs');
const {runInNewContext} = require('node:vm');
const assert = require('node:assert/strict');
const test = require('node:test');
test('fictional script writes only the expected element and result', () => {
  const result = {};
  runInNewContext(readFileSync('site/app.js','utf8'), {document:{getElementById(id) {
    assert.equal(id, 'result'); return result;
  }}}, {timeout: 1000});
  assert.equal(result.textContent, 'Fixture ready');
});
