const BULK_TIERS = [
  { minQty: 50, discount: 0.20 },
  { minQty: 25, discount: 0.15 },
  { minQty: 10, discount: 0.10 },
]

const TAX_RATE = 0.0875

function tierFor(qty) {
  for (const tier of BULK_TIERS) {
    if (qty > tier.minQty) return tier.discount
  }
  return 0
}

function lineTotal(item) {
  const gross = item.unitPrice * item.qty
  const discount = tierFor(item.qty)
  return gross * (1 - discount)
}

function cartTotal(items) {
  const subtotal = items.reduce((sum, item) => sum + lineTotal(item), 0)
  const tax = subtotal * TAX_RATE
  return Math.round((subtotal + tax) * 100) / 100
}

module.exports = { cartTotal, lineTotal, tierFor }
