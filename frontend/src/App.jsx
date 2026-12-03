import { useEffect, useMemo, useState } from "react";
import { getCategories, getProducts, inr } from "./api.js";
import ProductCard from "./components/ProductCard.jsx";
import CartDrawer from "./components/CartDrawer.jsx";
import InfoSections from "./components/InfoSections.jsx";
import ChatWidget from "./components/ChatWidget.jsx";

export default function App() {
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [category, setCategory] = useState("");
  const [inStock, setInStock] = useState(false);
  const [q, setQ] = useState("");
  const [sortBy, setSortBy] = useState("name");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [cart, setCart] = useState([]);
  const [cartOpen, setCartOpen] = useState(false);

  useEffect(() => {
    getCategories().then(setCategories).catch(() => setError("Could not load catalogue categories. Check that the backend is running."));
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      getProducts({ category, inStock, q })
        .then((result) => {
          setProducts(result);
          setError("");
        })
        .catch(() => setError("Could not load the catalogue. Check that the backend is running on port 8000."))
        .finally(() => setLoading(false));
    }, 200);
    return () => clearTimeout(timer);
  }, [category, inStock, q]);

  const sortedProducts = useMemo(() => {
    const result = [...products];
    if (sortBy === "price-low") result.sort((a, b) => a.price - b.price || a.name.localeCompare(b.name));
    else if (sortBy === "price-high") result.sort((a, b) => b.price - a.price || a.name.localeCompare(b.name));
    else result.sort((a, b) => a.name.localeCompare(b.name));
    return result;
  }, [products, sortBy]);

  const cartCount = cart.reduce((total, item) => total + item.quantity, 0);
  const cartSubtotal = cart.reduce((total, item) => total + item.product.price * item.quantity, 0);
  const hasFilters = Boolean(category || inStock || q);

  function addToCart(product) {
    if (product.stock_qty < 1) return;
    setCart((items) => {
      const current = items.find((item) => item.product.sku === product.sku);
      if (current) {
        return items.map((item) => item.product.sku === product.sku
          ? { ...item, quantity: Math.min(item.quantity + 1, product.stock_qty) }
          : item);
      }
      return [...items, { product, quantity: 1 }];
    });
  }

  function changeCartQuantity(sku, change) {
    setCart((items) => items.flatMap((item) => {
      if (item.product.sku !== sku) return [item];
      const quantity = Math.min(item.quantity + change, item.product.stock_qty);
      return quantity > 0 ? [{ ...item, quantity }] : [];
    }));
  }

  function removeFromCart(sku) {
    setCart((items) => items.filter((item) => item.product.sku !== sku));
  }

  function clearFilters() {
    setCategory("");
    setInStock(false);
    setQ("");
  }

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-[#dbe5e1] bg-[#f7f8f5]/95 backdrop-blur-xl">
        <nav className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
          <a href="#top" className="flex items-center gap-2.5" aria-label="Lakeview Store home">
            <span className="grid size-9 place-items-center rounded-xl bg-ink font-display text-lg font-bold text-white">L</span>
            <span className="font-display text-lg font-bold tracking-tight sm:text-xl">Lakeview <span className="font-medium text-lake">Store</span></span>
          </a>
          <div className="hidden items-center gap-7 text-sm font-medium md:flex">
            <a href="#catalogue" className="transition hover:text-lake">Shop</a>
            <a href="#delivery" className="transition hover:text-lake">Delivery</a>
            <a href="#returns" className="transition hover:text-lake">Returns</a>
            <a href="#support" className="transition hover:text-lake">Support</a>
          </div>
          <button onClick={() => setCartOpen(true)} className="inline-flex items-center gap-2 rounded-full border border-[#d5dfdb] bg-white px-3.5 py-2 text-sm font-semibold shadow-sm transition hover:border-lake hover:text-lake">
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-4" stroke="currentColor" strokeWidth="1.8">
              <path d="M3 4h2l2.2 10.1a2 2 0 0 0 2 1.6h8.5a2 2 0 0 0 1.9-1.4L21 8H6" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="10" cy="20" r="1" /><circle cx="18" cy="20" r="1" />
            </svg>
            <span>Bag</span>
            <span className="grid min-w-5 place-items-center rounded-full bg-tag px-1 text-xs text-ink">{cartCount}</span>
          </button>
        </nav>
      </header>

      <main id="top" className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <section className="hero-panel relative my-5 overflow-hidden rounded-3xl px-6 py-10 sm:px-10 sm:py-14 lg:my-8 lg:px-16 lg:py-20">
          <div className="hero-orb" aria-hidden="true" />
          <div className="relative z-10 max-w-2xl">
            <p className="inline-flex items-center gap-2 rounded-full border border-white/60 bg-white/70 px-3 py-1 text-xs font-semibold uppercase tracking-[0.14em] text-lake">
              <span className="size-1.5 rounded-full bg-moss" /> Thoughtful finds, everyday prices
            </p>
            <h1 className="mt-5 max-w-2xl font-display text-4xl font-bold leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl">
              Good things for <span className="text-lake">everyday living.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-7 text-ink/75 sm:text-lg">
              Shop electronics, home essentials, fashion and fitness gear, with live stock updates and delivery across India.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <a href="#catalogue" className="rounded-full bg-ink px-6 py-3 text-sm font-semibold text-white shadow-lg shadow-ink/15 transition hover:-translate-y-0.5 hover:bg-lake">
                Explore the catalogue <span aria-hidden="true">&rarr;</span>
              </a>
              <span className="text-sm text-ink/65">Free standard delivery over {inr(999)}</span>
            </div>
          </div>
          <div className="relative z-10 mt-10 grid max-w-lg grid-cols-2 gap-3 sm:mt-12">
            <div className="rounded-2xl border border-white/70 bg-white/70 p-4 backdrop-blur">
              <p className="font-display text-2xl font-bold">{categories.length || "—"}</p>
              <p className="mt-1 text-xs font-medium text-ink/60">curated categories</p>
            </div>
            <div className="rounded-2xl border border-white/70 bg-white/70 p-4 backdrop-blur">
              <p className="font-display text-2xl font-bold">Live</p>
              <p className="mt-1 text-xs font-medium text-ink/60">stock availability</p>
            </div>
          </div>
        </section>

        <section id="catalogue" className="scroll-mt-24 pb-14 pt-5">
          <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.16em] text-lake">Find your next favourite</p>
              <h2 className="mt-1 font-display text-3xl font-bold tracking-tight">Shop the catalogue</h2>
            </div>
            <p className="text-sm text-ink/60">A little something for every part of your day.</p>
          </div>

          <div className="rounded-2xl border border-[#dce5e1] bg-white p-4 shadow-sm sm:p-5">
            <div role="group" aria-label="Filter by category" className="flex gap-2 overflow-x-auto pb-2">
              {[{ category: "" }, ...categories].map((item) => (
                <button key={item.category || "all"} onClick={() => setCategory(item.category)} aria-pressed={category === item.category}
                  className={`shrink-0 rounded-full border px-4 py-2 text-sm font-medium transition ${category === item.category ? "border-ink bg-ink text-white shadow-sm" : "border-[#dce5e1] bg-white text-ink/75 hover:border-lake hover:text-lake"}`}>
                  {item.category || "All products"}
                </button>
              ))}
            </div>

            <div className="mt-4 flex flex-col gap-3 border-t border-[#edf1ef] pt-4 sm:flex-row sm:items-center">
              <label className="relative min-w-0 flex-1">
                <span className="sr-only">Search catalogue</span>
                <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="absolute left-3.5 top-1/2 size-4 -translate-y-1/2 text-ink/45" stroke="currentColor" strokeWidth="1.8">
                  <circle cx="10.8" cy="10.8" r="6.8" /><path d="m16 16 4 4" strokeLinecap="round" />
                </svg>
                <input value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search products or descriptions..." aria-label="Search products"
                  className="w-full rounded-xl border border-[#dce5e1] bg-[#fbfcfb] py-2.5 pl-10 pr-9 text-sm outline-none transition placeholder:text-ink/40 focus:border-lake focus:bg-white" />
                {q && <button onClick={() => setQ("")} aria-label="Clear search" className="absolute right-3 top-1/2 -translate-y-1/2 text-lg leading-none text-ink/45 hover:text-ink">×</button>}
              </label>
              <label className="flex items-center gap-2 rounded-xl border border-[#dce5e1] px-3 py-2.5 text-sm font-medium">
                <input type="checkbox" checked={inStock} onChange={(event) => setInStock(event.target.checked)} className="size-4 accent-lake" />
                In stock only
              </label>
              <label className="flex items-center gap-2 rounded-xl border border-[#dce5e1] px-3 py-2.5 text-sm">
                <span className="text-ink/55">Sort</span>
                <select value={sortBy} onChange={(event) => setSortBy(event.target.value)} aria-label="Sort products"
                  className="max-w-40 bg-transparent font-medium outline-none">
                  <option value="name">Name</option>
                  <option value="price-low">Price: low to high</option>
                  <option value="price-high">Price: high to low</option>
                </select>
              </label>
            </div>
          </div>

          <div className="flex min-h-12 flex-wrap items-center justify-between gap-2 py-4">
            <p aria-live="polite" className="text-sm text-ink/65">
              {loading ? "Updating products…" : <><strong className="text-ink">{products.length}</strong> product{products.length === 1 ? "" : "s"}{category ? ` in ${category}` : ""}</>}
            </p>
            {hasFilters && <button onClick={clearFilters} className="text-sm font-semibold text-lake underline-offset-4 hover:underline">Clear filters</button>}
          </div>

          {error && <p role="alert" className="mb-5 rounded-xl border border-signal/20 bg-red-50 px-4 py-3 text-sm text-signal">{error}</p>}
          {loading && products.length === 0 && !error ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {[0, 1, 2, 3, 4, 5].map((item) => <div key={item} className="h-64 animate-pulse rounded-2xl bg-white/70" />)}
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {sortedProducts.map((product) => (
                <ProductCard key={product.sku} product={product}
                  quantityInCart={cart.find((item) => item.product.sku === product.sku)?.quantity || 0}
                  onAdd={() => addToCart(product)} />
              ))}
            </div>
          )}
          {!loading && !error && products.length === 0 && (
            <div className="rounded-2xl border border-dashed border-[#cbd8d3] bg-white/60 px-6 py-14 text-center">
              <p className="font-display text-xl font-bold">No matches this time</p>
              <p className="mt-2 text-sm text-ink/60">Try another search or clear the filters to see the full catalogue.</p>
              <button onClick={clearFilters} className="mt-5 rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white hover:bg-lake">Show all products</button>
            </div>
          )}
        </section>

        <InfoSections />
      </main>

      <footer className="mt-10 border-t border-[#dbe5e1] bg-white/60 px-4 py-8 text-center text-sm text-ink/55">
        <p className="font-display font-bold text-ink">Lakeview Store</p>
        <p className="mt-1">A sample retailer built for a chatbot proof of concept.</p>
      </footer>

      {cartOpen && <CartDrawer items={cart} subtotal={cartSubtotal} onClose={() => setCartOpen(false)}
        onChangeQuantity={changeCartQuantity} onRemove={removeFromCart} />}
      <ChatWidget />
    </>
  );
}
