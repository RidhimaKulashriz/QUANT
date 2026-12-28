// Expected values come from src/jodicheck/luck.py on results/dev_returns.csv.
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { parse, deflated, pbo, sharpe } from '../src/audit.js'

const data = parse(readFileSync(new URL('../../results/dev_returns.csv', import.meta.url), 'utf8'))
const near = (a, b) => assert.ok(Math.abs(a - b) < 0.005, `${a} vs ${b}`)

test('deflated Sharpe matches Python', () => {
  near(deflated(data.cols[0], 15).dsr, 0.32978819974194273)
  near(deflated(data.cols[0], 15, data.cols.map(sharpe)).dsr, 0.3055373534324196)
})
test('overfitting probability matches Python', () => near(pbo(data.cols), 0.32142857142857145))
test('percentages are rejected', () => assert.match(parse('r\n' + '1.5\n'.repeat(80)).error, /decimal/))
