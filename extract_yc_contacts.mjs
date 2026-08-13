import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const inputPath = "/Users/choclate/Desktop/yc_companies.xlsx";
const outPath = "/private/tmp/yc_contacts_work/contacts_source.json";
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);
const sheet = workbook.worksheets.getItem("Companies");
const values = sheet.getRange("A1:P377").values;

const headers = values[0].map((v) => v == null ? "" : String(v));
console.log("HEADERS", JSON.stringify(headers));

function parsePeople(cell) {
  if (cell == null) return [];
  const lines = String(cell).split(/\r?\n/).map((s) => s.trim()).filter(Boolean);
  const people = [];
  for (const line of lines) {
    const m = line.match(/^(.+?):\s*(https?:\/\/www\.linkedin\.com\/in\/\S+)/i);
    if (m) {
      const name = m[1].trim();
      const linkedin = m[2].replace(/[),.;]+$/, "");
      if (!people.some((p) => p.linkedin === linkedin)) people.push({ name, linkedin });
    }
  }
  return people.slice(0, 2);
}

const records = [];
for (let i = 1; i < values.length; i++) {
  const row = values[i];
  const company = row[0] == null ? "" : String(row[0]).trim();
  const website = row[6] == null ? "" : String(row[6]).trim();
  const people = parsePeople(row[9]);
  if (people.length) records.push({ row: i + 1, company, website, people });
}

const stats = {
  sheet: sheet.name,
  rowCount: values.length - 1,
  companiesWithContacts: records.length,
  peopleToEnrich: records.reduce((sum, r) => sum + r.people.length, 0),
  firstRows: records.slice(0, 12),
};
console.log(JSON.stringify(stats, null, 2));
await fs.writeFile(outPath, JSON.stringify({ headers, records }, null, 2));
