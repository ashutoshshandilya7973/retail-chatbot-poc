import { useEffect, useRef, useState } from "react";
import { sendChat, resetChat } from "../api.js";
import ResultTable from "./ResultTable.jsx";

const SUGGESTIONS = [
  "What products are currently available?",
  "Which product has the lowest price?",
  "Which products have fewer than 10 units in stock?",
  "What is the total value of the available inventory?",
  "Show all products under Fashion",
  "What payment and delivery options are available?",
  "What is the return and refund policy?",
];
const ROUTE_LABEL = { db: "Live database", kb: "Knowledge base", both: "Database + knowledge base", blocked: "Blocked" };
const WELCOME = { role: "bot", text: "Hi, I'm the Lakeview assistant. Ask me about products, live stock and prices, order status, or our delivery, payment and return policies." };

export default function ChatWidget() {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([WELCOME]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const session = useRef(crypto.randomUUID());
  const end = useRef(null);

  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [messages, busy, open]);
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function ask(text) {
    const q = text.trim();
    if (!q || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setBusy(true);
    try {
      const r = await sendChat(q, session.current);
      setMessages((m) => [...m, { role: "bot", text: r.answer, data: r }]);
    } catch {
      setMessages((m) => [...m, { role: "bot", text: "I couldn't reach the store server. Check that the backend is running, then try again." }]);
    } finally {
      setBusy(false);
    }
  }

  function newChat() {
    resetChat(session.current);
    session.current = crypto.randomUUID();
    setMessages([WELCOME]);
  }

  if (!open)
    return (
      <button onClick={() => setOpen(true)} className="fixed bottom-5 right-5 z-50 inline-flex items-center gap-2.5 rounded-full bg-ink px-5 py-3 font-medium text-white shadow-xl shadow-ink/20 transition hover:-translate-y-0.5 hover:bg-lake">
        <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="1.8">
          <path d="M5 18.5 3.8 21l4.3-1.1a9 9 0 1 0-3.1-1.4Z" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M8 12h8M8 8.5h5" strokeLinecap="round" />
        </svg>
        Ask Lakeview
      </button>
    );

  return (
    <section aria-label="Store assistant" className="fixed inset-x-3 bottom-3 z-50 flex max-h-[85vh] flex-col overflow-hidden rounded-lg border border-[#c9d4d2] bg-paper shadow-2xl sm:inset-x-auto sm:right-5 sm:bottom-5 sm:w-[26rem]">
      <header className="flex items-center justify-between bg-ink px-4 py-3.5 text-white">
        <div className="flex items-center gap-3">
          <span className="grid size-9 place-items-center rounded-full bg-white/10">
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" className="size-5" stroke="currentColor" strokeWidth="1.7">
              <path d="M5 18.5 3.8 21l4.3-1.1a9 9 0 1 0-3.1-1.4Z" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M8 12h8M8 8.5h5" strokeLinecap="round" />
            </svg>
          </span>
          <div>
            <h2 className="font-display text-base font-bold leading-tight">Lakeview assistant</h2>
            <p className="mt-0.5 text-[11px] text-white/65">Product and store help</p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-sm">
          <button onClick={newChat} className="rounded-full border border-white/25 px-3 py-1.5 text-xs transition hover:bg-white/10">New chat</button>
          <button onClick={() => setOpen(false)} aria-label="Close chat" className="grid size-8 place-items-center rounded-full text-xl leading-none transition hover:bg-white/10">×</button>
        </div>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto p-4" aria-live="polite">
        {messages.map((m, i) => (
          <div key={i} className={m.role === "user" ? "flex justify-end" : ""}>
            <div className={m.role === "user" ? "max-w-[85%] rounded-lg bg-lake px-3 py-2 text-sm text-white" : "max-w-full text-sm"}>
              {m.role === "bot" && m.data?.route && (
                <p className="mb-1 text-xs font-medium text-lake">
                  {ROUTE_LABEL[m.data.route] || ""}
                  {m.data.row_count != null && ` · ${m.data.row_count} result row${m.data.row_count === 1 ? "" : "s"}`}
                </p>
              )}
              <p className="whitespace-pre-line leading-relaxed">{m.text}</p>
              {m.data?.rows?.length > 0 && <ResultTable columns={m.data.columns} rows={m.data.rows} />}
              {m.data?.sql && (
                <details className="mt-2 text-xs text-ink/70">
                  <summary className="cursor-pointer">View generated SQL</summary>
                  <pre className="mt-1 overflow-x-auto rounded bg-white p-2 whitespace-pre-wrap">{m.data.sql}</pre>
                </details>
              )}
              {m.data?.sources?.length > 0 && <p className="mt-2 text-xs text-ink/60">Source: {m.data.sources.slice(0, 2).join("; ")}</p>}
            </div>
          </div>
        ))}
        {messages.length === 1 && (
          <div className="flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button key={s} onClick={() => ask(s)} className="rounded-full border border-lake px-3 py-1 text-left text-xs text-lake hover:bg-lake hover:text-white">{s}</button>
            ))}
          </div>
        )}
        {busy && <p className="text-sm text-ink/60">Looking that up…</p>}
        <div ref={end} />
      </div>

      <div className="flex gap-2 border-t border-[#c9d4d2] bg-white p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask(input)}
          maxLength={500}
          placeholder="Ask about stock, prices, delivery…"
          aria-label="Your question"
          className="min-w-0 flex-1 rounded border border-[#c9d4d2] px-3 py-2 text-sm"
        />
        <button onClick={() => ask(input)} disabled={busy || !input.trim()} className="rounded-xl bg-ink px-4 py-2 text-sm font-semibold text-white transition hover:bg-lake disabled:cursor-not-allowed disabled:opacity-40">Send</button>
      </div>
    </section>
  );
}
