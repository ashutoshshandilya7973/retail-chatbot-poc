import { inr } from "../api.js";

const MONEY = /price|value|amount|fee|cost|total|worth/i;
const label = (c) => c.replace(/_/g, " ");
const cell = (col, v) => {
  if (v === null || v === undefined) return "-";
  if (typeof v === "number" && MONEY.test(col) && !/count/i.test(col)) return inr(v);
  return String(v);
};

export default function ResultTable({ columns, rows }) {
  return (
    <div className="mt-2 max-h-64 overflow-auto rounded border border-[#c9d4d2] bg-white">
      <table className="w-full text-left text-xs">
        <thead className="sticky top-0 bg-ink text-white">
          <tr>{columns.map((c) => <th key={c} className="whitespace-nowrap px-2 py-1.5 font-medium capitalize">{label(c)}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-[#e3eae8]">
              {columns.map((c) => <td key={c} className="whitespace-nowrap px-2 py-1.5">{cell(c, r[c])}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
