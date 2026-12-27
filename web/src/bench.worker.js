import { loadBook } from './engine'
onmessage = async () => {
  const b = await loadBook(), N = 200000
  const orders = Array.from({ length: N }, (_, i) => [BigInt(i + 1), Math.random() < .5 ? 0 : 1, BigInt(990 + Math.floor(Math.random() * 21)), BigInt(1 + i % 20)])
  b.book_reset()
  const t = performance.now()
  for (const o of orders) b.book_add(...o)
  postMessage(N / ((performance.now() - t) / 1000))
}
