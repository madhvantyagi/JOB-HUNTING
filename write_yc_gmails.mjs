import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const inputPath = "/Users/choclate/Desktop/yc_companies.xlsx";
const resultsPath = "/Users/choclate/Desktop/Job Hunting/apollo_results_min.json";
const outputPath = "/Users/choclate/Desktop/Job Hunting/yc_companies_with_gmails.xlsx";
const previewPath = "/private/tmp/yc_contacts_work/Companies_with_Gmail_preview.png";

const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);
const sheet = workbook.worksheets.getItem("Companies");
const results = JSON.parse(await fs.readFile(resultsPath, "utf8"));

const byRow = new Map();
for (const item of results) {
  if (!item.email) continue;
  const current = byRow.get(item.row) ?? [];
  if (!current.some((x) => x.email === item.email)) current.push({ name: item.name, email: item.email });
  byRow.set(item.row, current);
}

const gmailValues = [["Gmail"]];
for (let row = 2; row <= 377; row++) {
  const entries = byRow.get(row) ?? [];
  gmailValues.push([entries.map((x) => `${x.name}, ${x.email}`).join("; ")]);
}

// Match the existing final column's formatting, then replace only its contents.
sheet.getRange("Q1:Q377").copyFrom(sheet.getRange("P1:P377"), "all");
sheet.getRange("Q1:Q377").values = gmailValues;
sheet.getRange("Q1").format = {
  fill: "#404040",
  font: { bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#BFBFBF" },
};
sheet.getRange("Q2:Q377").format = {
  verticalAlignment: "top",
  wrapText: true,
  borders: { preset: "all", style: "thin", color: "#BFBFBF" },
};
sheet.getRange("Q1:Q377").format.columnWidth = 32;

const key = await workbook.inspect({
  kind: "table",
  sheetId: "Companies",
  range: "A1:Q20",
  include: "values,formulas",
  tableMaxRows: 20,
  tableMaxCols: 17,
  tableMaxCellChars: 240,
  maxChars: 12000,
});
console.log("KEY_RANGE\n" + key.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log("FORMULA_ERRORS\n" + errors.ndjson);

const preview = await workbook.render({ sheetName: "Companies", range: "P1:Q30", scale: 1.6, format: "png" });
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(outputPath);
console.log(JSON.stringify({ outputPath, rowsWithEmail: byRow.size, emailsWritten: results.filter((x) => x.email).length }));
