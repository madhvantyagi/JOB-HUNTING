import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "/Users/choclate/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs";

const outputPath = "/Users/choclate/Desktop/Job Hunting/yc_companies_with_gmails.xlsx";
const previewPath = "/private/tmp/yc_contacts_work/Companies_with_Gmail_saved_preview.png";
const input = await FileBlob.load(outputPath);
const workbook = await SpreadsheetFile.importXlsx(input);
const sheet = workbook.worksheets.getItem("Companies");
const values = sheet.getRange("Q1:Q377").values;
const nonEmpty = values.slice(1).filter((row) => row[0] != null && String(row[0]).trim() !== "");
console.log(JSON.stringify({
  header: values[0][0],
  rowsWithGmail: nonEmpty.length,
  sample: values.slice(0, 10),
}));
const preview = await workbook.render({ sheetName: "Companies", range: "P1:Q30", scale: 1.6, format: "png" });
await fs.writeFile(previewPath, new Uint8Array(await preview.arrayBuffer()));
