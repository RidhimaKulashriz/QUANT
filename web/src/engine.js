import url from '../../engine/wasm/order_book.wasm?url'
export async function loadBook() {
  const mod = await WebAssembly.compile(await (await fetch(url)).arrayBuffer()), imp = {}
  WebAssembly.Module.imports(mod).forEach(i => (imp[i.module] ||= {})[i.name] = () => 0)
  const x = (await WebAssembly.instantiate(mod, imp)).exports
  x._initialize?.()
  return x
}
