import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const inputPath = "/Users/choclate/Desktop/yc_companies.xlsx";
const outDir = "/private/tmp/yc_contacts_work";
const input = await FileBlob.load(inputPath);
const workbook = await SpreadsheetFile.importXlsx(input);

const summary = await workbook.inspect({
  kind: "workbook,sheet,table",
  maxChars: 12000,
  tableMaxRows: 8,
  tableMaxCols: 12,
  tableMaxCellChars: 160,
});
console.log("SUMMARY\n" + summary.ndjson);

const sheets = workbook.worksheets.items;
for (const sheet of sheets) {
  const used = sheet.getUsedRange();
  console.log(`SHEET ${sheet.name} USED ${used?.address ?? "unknown"}`);
  const region = await workbook.inspect({
    kind: "region",
    sheetId: sheet.name,
    range: "A1:K30",
    maxChars: 18000,
  });
  console.log(`REGION ${sheet.name}\n${region.ndjson}`);
  const preview = await workbook.render({ sheetName: sheet.name, range: "A1:K30", scale: 1.5, format: "png" });
  await fs.writeFile(`${outDir}/${sheet.name.replace(/[^a-z0-9]+/gi, "_")}_preview.png`, new Uint8Array(await preview.arrayBuffer()));
}
