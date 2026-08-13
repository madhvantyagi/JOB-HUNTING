import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const input = await FileBlob.load("/Users/choclate/Desktop/yc_companies.xlsx");
const workbook = await SpreadsheetFile.importXlsx(input);
const sheet = workbook.worksheets.getItem("Companies");
const values = sheet.getRange("A1:P377").values;

const people = [];
const seen = new Set();
const rowCounts = [];
for (let i = 1; i < values.length; i++) {
  const company = values[i][0] == null ? "" : String(values[i][0]).trim();
  const website = values[i][6] == null ? "" : String(values[i][6]).trim();
  const cell = values[i][9];
  const matches = cell == null ? [] : String(cell).split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  let count = 0;
  for (const line of matches) {
    const m = line.match(/^(.+?):\s*(https?:\/\/www\.linkedin\.com\/in\/\S+)/i);
    if (!m) continue;
    const linkedin = m[2].replace(/[),.;]+$/, "");
    const name = m[1].trim();
    if (seen.has(linkedin)) continue;
    seen.add(linkedin);
    people.push({ row: i + 1, company, website, name, linkedin });
    count++;
  }
  if (count) rowCounts.push({ row: i + 1, company, count });
}

console.log(JSON.stringify({
  totalUniqueLinkedInUrls: people.length,
  companiesWithLinkedInUrls: rowCounts.length,
  duplicateUrlsRemoved: matchesTotal(values) - people.length,
  exceeds700: people.length > 700,
  firstRows: people.slice(0, 10),
}, null, 2));
await fs.writeFile("/private/tmp/yc_contacts_work/all_contacts.json", JSON.stringify(people, null, 2));

function matchesTotal(rows) {
  let total = 0;
  for (let i = 1; i < rows.length; i++) {
    const cell = rows[i][9];
    if (cell == null) continue;
    for (const line of String(cell).split(/\r?\n/)) {
      if (/^.+?:\s*https?:\/\/www\.linkedin\.com\/in\/\S+/i.test(line.trim())) total++;
    }
  }
  return total;
}
