import { inr } from "../api.js";

const STATUS = {
  "In Stock": { dot: "bg-moss", text: "text-moss", label: (product) => `${product.stock_qty} in stock` },
  "Low Stock": { dot: "bg-signal", text: "text-signal", label: (product) => `Only ${product.stock_qty} left` },
  "Out of Stock": { dot: "bg-ink/30", text: "text-ink/55", label: () => "Out of stock" },
};

const CATEGORY_MARK = {
  Electronics: "EL",
  "Home & Kitchen": "HK",
  Fashion: "FA",
  "Sports & Fitness": "SF",
};

export default function ProductCard({ product, quantityInCart, onAdd }) {
  const status = STATUS[product.availability] || STATUS["Out of Stock"];
  const available = product.stock_qty > 0;

  return (
    <article className="group flex flex-col overflow-hidden rounded-2xl border border-[#dce5e1] bg-white shadow-sm transition duration-200 hover:-translate-y-1 hover:border-[#c5d6cf] hover:shadow-lg hover:shadow-ink/5">
      <div className="flex items-center justify-between border-b border-[#edf1ef] bg-[#f7f9f7] px-5 py-3">
        <p className="text-xs font-semibold uppercase tracking-[0.12em] text-lake">{product.category}</p>
        <span className="grid size-9 place-items-center rounded-xl bg-[#e8f0ec] font-display text-xs font-bold text-ink/65">
          {CATEGORY_MARK[product.category] || "LV"}
        </span>
      </div>
      <div className="flex flex-1 flex-col p-5">
        <h3 className="font-display text-lg font-bold leading-snug tracking-tight">{product.name}</h3>
        <p className="mt-2 flex-1 text-sm leading-6 text-ink/65">{product.description}</p>
        <div className="mt-5 flex items-center justify-between gap-3">
          <span className="font-display text-xl font-bold">{inr(product.price)}</span>
          <span className={`inline-flex items-center gap-1.5 text-xs font-semibold ${status.text}`}>
            <span className={`size-1.5 rounded-full ${status.dot}`} />
            {status.label(product)}
          </span>
        </div>
        <div className="mt-4 flex items-center justify-between gap-3 border-t border-[#edf1ef] pt-4">
          <span className="text-xs text-ink/45">SKU {product.sku}</span>
          <div className="flex items-center gap-2">
            {quantityInCart > 0 && <span className="text-xs font-medium text-lake">{quantityInCart} in bag</span>}
            <button onClick={onAdd} disabled={!available}
              className="rounded-full bg-ink px-4 py-2 text-xs font-semibold text-white transition hover:bg-lake disabled:cursor-not-allowed disabled:bg-[#dfe5e2] disabled:text-ink/40">
              {available ? "Add to bag" : "Sold out"}
            </button>
          </div>
        </div>
      </div>
    </article>
  );
}
