const json = async (res) => {
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.json();
};

export const getCategories = () => fetch("/api/categories").then(json);

export const getProducts = ({ category, inStock, q }) => {
  const p = new URLSearchParams();
  if (category) p.set("category", category);
  if (inStock) p.set("in_stock", "true");
  if (q) p.set("q", q);
  return fetch(`/api/products?${p}`).then(json);
};

export const sendChat = (message, sessionId) =>
  fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, session_id: sessionId }),
  }).then(json);

export const resetChat = (sessionId) => fetch(`/api/chat/${sessionId}`, { method: "DELETE" });

export const inr = (n) => "Rs. " + Number(n).toLocaleString("en-IN", { maximumFractionDigits: 2 });
