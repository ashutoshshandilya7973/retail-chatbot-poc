// Policy facts mirror knowledge/knowledge_base.md (generated from scripts/build_data.py).
const Block = ({ id, title, children }) => (
  <section id={id} className="scroll-mt-24 border-t border-[#dbe5e1] py-12">
    <p className="text-xs font-semibold uppercase tracking-[0.16em] text-lake">The details</p>
    <h2 className="mt-1 font-display text-2xl font-bold tracking-tight sm:text-3xl">{title}</h2>
    <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{children}</div>
  </section>
);
const Item = ({ title, children }) => (
  <div className="rounded-2xl border border-[#dce5e1] bg-white p-5 shadow-sm">
    <span className="mb-4 block h-1 w-8 rounded-full bg-tag" />
    <h3 className="font-display font-bold">{title}</h3>
    <p className="mt-2 max-w-prose text-sm leading-6 text-ink/65">{children}</p>
  </div>
);

export default function InfoSections() {
  return (
    <>
      <Block id="delivery" title="Delivery and payment">
        <Item title="Standard delivery">3 to 5 business days. Rs. 49, free on orders of Rs. 999 and above.</Item>
        <Item title="Express delivery">1 to 2 business days for a flat Rs. 149 per order.</Item>
        <Item title="Store pickup">Free. Collect from the Kolkata warehouse (Salt Lake Sector V) within 4 hours, Monday to Saturday, 10 AM to 6 PM.</Item>
        <Item title="Pay your way">UPI, credit and debit cards, net banking and wallets. Cash on Delivery up to Rs. 10,000 at no extra charge.</Item>
        <Item title="No-cost EMI">3 or 6 months on orders above Rs. 5,000 with eligible credit cards.</Item>
        <Item title="Dispatch times">Orders placed before 2 PM IST ship the same day. Sundays and public holidays are not business days.</Item>
      </Block>
      <Block id="returns" title="Cancellations, returns and refunds">
        <Item title="Cancel for free">Until the order ships (status Pending or Processing). Shipped orders can be refused or returned.</Item>
        <Item title="Returns">30 days from delivery for Fashion, Home and Kitchen and Sports and Fitness. 10 days for Electronics. Items must be unused, in original packaging.</Item>
        <Item title="Refunds">UPI and wallets in 2 to 3 business days; cards and net banking in 5 to 7 business days, after the item passes inspection.</Item>
      </Block>
      <Block id="support" title="Customer support">
        <Item title="Email">support@lakeview.example. We reply within 24 hours.</Item>
        <Item title="Phone">1800-000-0123 (toll free), Monday to Saturday, 9 AM to 8 PM IST.</Item>
        <Item title="Chat">Use the assistant at the bottom right for stock, prices, order status and policies.</Item>
      </Block>
    </>
  );
}
