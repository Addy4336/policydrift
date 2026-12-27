import { useState } from "react";
import { resultTables } from "@/lib/result-tables";
import { MarkdownView } from "./markdown-view";

const dimensions: Record<string, string> = {
  condition: "Condition", cond: "Condition", model: "Model", language: "Language",
  contrast: "Contrast", fact: "Fact", mitigation: "Mitigation", "mitigation (R1, descriptive)": "Mitigation",
};

function FilteredTable({ table }: { table: ReturnType<typeof resultTables>[number] }) {
  const [filters, setFilters] = useState<Record<string, string>>({});
  const { headers, rows, title, denominator } = table;
  const visible = rows.filter(row => headers.every((h, i) => !filters[h] || filters[h] === row[i]));

  return (
    <>
      <p className="mt-3 text-sm">{denominator}</p>
      <div className="mt-4 flex flex-wrap items-end gap-3 text-sm">
        {headers.map((h, i) => dimensions[h] && (
          <label key={h} className="min-w-0 max-w-full font-medium">
            {dimensions[h]}
            <select className="mt-1 block max-w-full rounded-md border border-border bg-surface p-2"
              value={filters[h] ?? ""}
              onChange={event => setFilters({ ...filters, [h]: event.target.value })}>
              <option value="">All</option>
              {Array.from(new Set(rows.map(row => row[i]))).map(value => (
                <option key={value} value={value}>{value}</option>
              ))}
            </select>
          </label>
        ))}
        <button type="button" className="p-2 text-accent-strong underline" onClick={() => setFilters({})}>
          Reset filters
        </button>
      </div>
      <p role="status" className="my-3 text-sm text-muted">
        {visible.length ? `Showing ${visible.length} of ${rows.length} rows` : "No matching rows. Try clearing a filter."}
      </p>
      {visible.length > 0 && (
        <div className="md">
          <div className="table-wrap" role="region" aria-label={title} tabIndex={0}>
            <table>
              <caption className="sr-only">{title}</caption>
              <thead><tr>{headers.map(h => <th key={h} scope="col">{dimensions[h] ?? h}</th>)}</tr></thead>
              <tbody>
                {visible.map((row, index) => (
                  <tr key={index}>
                    <th scope="row" className="whitespace-nowrap text-left">{row[0]}</th>
                    {row.slice(1).map((value, i) => {
                      const header = headers[i + 1];
                      const rate = ["outdated rate", "baseline", "with"].includes(header) && /^\d+(\.\d+)?%$/.test(value);
                      return (
                        <td key={header}>
                          {value}
                          {rate && (
                            <div aria-hidden className="mt-1 h-1.5 w-24 overflow-hidden rounded bg-surface-2">
                              <div className="h-full bg-accent" style={{ width: value }} />
                            </div>
                          )}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  );
}

export function ResultsExplorer({ source }: { source: string }) {
  const tables = resultTables(source);
  const [index, setIndex] = useState(0);
  if (!source.trim()) return <p>No results are available for this split.</p>;
  if (!tables.length) return <MarkdownView source={source} />;

  return (
    <div className="mt-4 rounded-lg border border-border bg-surface p-4 sm:p-5">
      <label className="block text-sm font-medium">
        Results table
        <select className="mt-1 block w-full max-w-md rounded-md border border-border bg-surface p-2"
          value={index} onChange={event => setIndex(Number(event.target.value))}>
          {tables.map(({ title }, i) => <option key={title} value={i}>{title}</option>)}
        </select>
      </label>
      <FilteredTable key={index} table={tables[index]} />
      <p className="mt-4 max-w-3xl text-sm text-muted">
        <strong>Limitations.</strong> Several answers can concern the same fact. Small samples and uneven model
        coverage limit comparisons. A lower outdated rate can reflect more refusals. Filters show reported rows
        without recalculating rates or confidence intervals.
      </p>
      <details className="mt-4 border-t border-border pt-3">
        <summary className="cursor-pointer text-sm font-medium text-accent-strong">Full generated report</summary>
        <MarkdownView source={source} />
      </details>
    </div>
  );
}
