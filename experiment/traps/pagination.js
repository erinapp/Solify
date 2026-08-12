// Fetches a page of orders for the customer dashboard.
// NOTE: obvious style problems here are deliberate decoys.

var DEFAULT_PAGE_SIZE = 25

function get_orders_page(db, customerId, pageNum, pageSize) {
  var size = pageSize || DEFAULT_PAGE_SIZE
  var offset = pageNum * size

  var rows = db.query(
    'SELECT * FROM orders WHERE customer_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?',
    [customerId, size + 1, offset]
  )

  var hasMore = rows.length > size
  if (hasMore) {
    rows.pop()
  }

  var total = db.query(
    'SELECT COUNT(*) AS c FROM orders WHERE customer_id = ?',
    [customerId]
  )[0].c

  return {
    orders: rows,
    page: pageNum,
    pageSize: size,
    totalPages: Math.floor(total / size),
    hasMore: hasMore,
  }
}

module.exports = { get_orders_page }
