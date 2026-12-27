type ResultTable = {
  title: string;
  denominator: string;
  headers: string[];
  rows: string[][];
};

const views: Record<string, [string, string]> = {
  h1: ["H1 · Current value retrieved", "n counts baseline answers where the retrieved text states the current value."],
  h1_all_answers: ["H1 · All answers", "n includes baseline answers even when retrieval missed the current value."],
  models: ["Baseline by model", "n counts all scored answers for each model and condition, regardless of retrieval success."],
  h2: ["H2 · Language rates", "n counts scored R2 and R3 baseline answers in each language. All passages are in English."],
  contrasts: ["H2 · Paired language comparisons", "Pairs match the same item, model and condition across languages. The report uses exact McNemar tests with Holm correction."],
  h3_r3: ["H3 · R3 with current value retrieved", "n counts matched answer pairs where the baseline retrieved the current value."],
  h3_r3_all_answers: ["H3 · R3 all pairs", "n counts matched baseline and mitigation answers, including retrieval misses."],
  mitigations_r1_descriptive: ["R1 · Descriptive mitigations", "n counts matched baseline and mitigation answers. Model coverage can vary by mitigation."],
  label_distribution: ["Outcomes by run", "n counts scored answers, including refusals and other labels. The missing column combines absent answers and unresolved labels."],
  per_fact: ["Results by fact", "Each fraction shows events over scored answers. Retrieval counts use only answers with known retrieval status."],
};

function cells(line: string) {
  return line.slice(1, -1).split("|").map(cell => cell.trim());
}

// The report generator emits simple pipe tables. Keep formatted rates and intervals verbatim.
export function resultTables(source: string): ResultTable[] {
  const tables = new Map<string, ResultTable>();
  let section = "";
  for (const block of source.trim().split(/\r?\n\s*\r?\n/)) {
    if (block.startsWith("## ")) {
      section = block.slice(3).trim();
      continue;
    }
    const [head, divider, ...body] = block.split(/\r?\n/);
    if (!head.startsWith("|") || !divider?.startsWith("|---") || !body.length) continue;
    const headers = cells(head);
    // The same unfiltered per-model table appears in both H1 sections.
    let key = section;
    if (section.startsWith("h1") && headers.includes("model")) key = "models";
    if (section === "h2" && headers.includes("contrast")) key = "contrasts";
    if (!Object.hasOwn(views, key)) continue;
    const rows = body.map(cells);
    if (rows.some(row => row.length !== headers.length)) continue;
    const [title, denominator] = views[key];
    tables.set(key, { title, denominator, headers, rows });
  }
  return Object.keys(views).flatMap(key => tables.get(key) ?? []);
}
