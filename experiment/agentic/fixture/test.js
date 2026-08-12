const assert = require('assert')
const { cartTotal, tierFor } = require('./cart')

let failures = 0
function check(name, fn) {
  try {
    fn()
    console.log(`  ok   ${name}`)
  } catch (e) {
    failures++
    console.log(`  FAIL ${name}`)
    console.log(`       ${e.message}`)
  }
}

check('no discount below 10 units', () => {
  assert.strictEqual(tierFor(9), 0)
})

check('10 units earns the 10% tier', () => {
  assert.strictEqual(tierFor(10), 0.10)
})

check('25 units earns the 15% tier', () => {
  assert.strictEqual(tierFor(25), 0.15)
})

check('50 units earns the 20% tier', () => {
  assert.strictEqual(tierFor(50), 0.20)
})

check('cart of exactly 10 units applies bulk pricing', () => {
  // 10 x $20.00 = $200.00, less 10% = $180.00, plus 8.75% tax = $195.75
  assert.strictEqual(cartTotal([{ unitPrice: 20.0, qty: 10 }]), 195.75)
})

check('mixed cart totals correctly', () => {
  // 30 x $10 = $300 less 15% = $255 ; 5 x $4 = $20 no discount
  // subtotal 275, tax 24.0625 -> 299.06
  assert.strictEqual(cartTotal([
    { unitPrice: 10.0, qty: 30 },
    { unitPrice: 4.0, qty: 5 },
  ]), 299.06)
})

console.log(failures === 0 ? '\nall passed' : `\n${failures} failing`)
process.exit(failures === 0 ? 0 : 1)
