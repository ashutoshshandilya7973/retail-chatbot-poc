import { useEffect } from "react";
import { inr } from "../api.js";

export default function CartDrawer({ items, subtotal, onClose, onChangeQuantity, onRemove }) {
  useEffect(() => {
    const handleKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onClose]);

  return (
    <div className="fixed inset-0 z-[70] flex justify-end">
      <button onClick={onClose} aria-label="Close shopping bag" className="absolute inset-0 bg-ink/40 backdrop-blur-[2px]" />
      <section role="dialog" aria-modal="true" aria-labelledby="bag-title" className="relative flex h-full w-full max-w-md flex-col bg-[#fbfcfa] shadow-2xl">
        <header className="flex items-center justify-between border-b border-[#e1e8e4] px-5 py-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-lake">Your picks</p>
            <h2 id="bag-title" className="font-display text-2xl font-bold">Shopping bag <span className="text-ink/45">({items.reduce((count, item) => count + item.quantity, 0)})</span></h2>
          </div>
          <button onClick={onClose} aria-label="Close shopping bag" className="grid size-9 place-items-center rounded-full border border-[#dce5e1] text-xl leading-none transition hover:bg-white">×</button>
        </header>

        {items.length === 0 ? (
          <div className="flex flex-1 flex-col items-center justify-center px-8 text-center">
            <span className="grid size-16 place-items-center rounded-full bg-[#eaf1ee] text-lake">
              <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-7" stroke="currentColor" strokeWidth="1.7">
                <path d="M3 4h2l2.2 10.1a2 2 0 0 0 2 1.6h8.5a2 2 0 0 0 1.9-1.4L21 8H6" strokeLinecap="round" strokeLinejoin="round" />
                <circle cx="10" cy="20" r="1" /><circle cx="18" cy="20" r="1" />
              </svg>
            </span>
            <h3 className="mt-5 font-display text-xl font-bold">Your bag is taking a breather</h3>
            <p className="mt-2 text-sm leading-6 text-ink/60">Add something you like from the catalogue and it will show up here.</p>
            <button onClick={onClose} className="mt-6 rounded-full bg-ink px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-lake">Keep browsing</button>
          </div>
        ) : (
          <>
            <div className="flex-1 space-y-3 overflow-y-auto p-4">
              {items.map(({ product, quantity }) => (
                <article key={product.sku} className="rounded-2xl border border-[#e0e8e4] bg-white p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-xs font-medium text-lake">{product.category}</p>
                      <h3 className="mt-1 font-display font-bold leading-snug">{product.name}</h3>
                      <p className="mt-1 text-sm font-semibold">{inr(product.price)}</p>
                    </div>
                    <button onClick={() => onRemove(product.sku)} aria-label={`Remove ${product.name}`} className="rounded-lg px-2 py-1 text-xs font-medium text-ink/50 underline-offset-2 hover:text-signal hover:underline">Remove</button>
                  </div>
                  <div className="mt-4 flex items-center justify-between">
                    <div className="inline-flex items-center rounded-full border border-[#dce5e1]">
                      <button onClick={() => onChangeQuantity(product.sku, -1)} aria-label={`Decrease ${product.name} quantity`} className="grid size-8 place-items-center rounded-l-full hover:bg-[#f1f5f2]">-</button>
                      <span className="min-w-8 text-center text-sm font-semibold" aria-label={`Quantity ${quantity}`}>{quantity}</span>
                      <button onClick={() => onChangeQuantity(product.sku, 1)} disabled={quantity >= product.stock_qty} aria-label={`Increase ${product.name} quantity`} className="grid size-8 place-items-center rounded-r-full hover:bg-[#f1f5f2] disabled:cursor-not-allowed disabled:opacity-35">+</button>
                    </div>
                    <p className="text-sm font-bold">{inr(product.price * quantity)}</p>
                  </div>
                </article>
              ))}
            </div>
            <footer className="border-t border-[#e1e8e4] bg-white p-5">
              <div className="flex items-center justify-between">
                <span className="text-sm text-ink/65">Subtotal</span>
                <strong className="font-display text-xl">{inr(subtotal)}</strong>
              </div>
              <p className="mt-2 text-xs leading-5 text-ink/55">Delivery is calculated according to the store policy. Checkout is not connected in this demo.</p>
              <button onClick={onClose} className="mt-4 w-full rounded-xl border border-ink bg-ink py-3 text-sm font-semibold text-white transition hover:bg-lake">Continue shopping</button>
            </footer>
          </>
        )}
      </section>
    </div>
  );
}
