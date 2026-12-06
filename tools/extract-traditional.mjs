import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdir, readFile } from "node:fs/promises";
import { fileURLToPath, pathToFileURL } from "node:url";
import { compileFunction } from "node:vm";
import { writeImmutable } from "./convert-vocabulary.mjs";

const root = fileURLToPath(new URL("../", import.meta.url));
const output = new URL("../vocabulary/runtime/traditional-v1.0.0/traditional.json", import.meta.url);
const tableStart = "  const anchors = {";
const algorithmStart = "  function normalizeHex(";
const exportStart = "  globalThis.paintChipNamer = {";
const hexBytes = Array.from({ length: 256 }, (_, value) => value.toString(16).toUpperCase().padStart(2, "0"));

export function readTaggedScript() {
  return execFileSync("git", ["show", "v1.0.0:script.js"], { cwd: root, encoding: "utf8" });
}

function evaluate(source, vocabulary) {
  const globals = {};
  compileFunction(source, ["globalThis", "document", "traditionalVocabulary"], {
    filename: "v1.0.0/script.js",
  })(globals, undefined, vocabulary);
  return globals;
}

export function extractTraditional(source) {
  const start = source.indexOf(exportStart);
  assert(start >= 0, "Could not find the tagged naming API");
  const instrumented = source.slice(0, start) +
    "  globalThis.tables = { anchors, neutralNames, colorNames };\n" + source.slice(start);
  return evaluate(instrumented).tables;
}

export function verifyTraditional(source, vocabulary, allColors = false) {
  assert.deepEqual(vocabulary, extractTraditional(source), "The extracted tables must exactly match the inline tables");
  const start = source.indexOf(tableStart);
  const end = source.indexOf(algorithmStart);
  assert(start >= 0 && end > start, "Could not isolate the tagged vocabulary declarations");
  const replaced = source.slice(0, start) +
    "  const { anchors, neutralNames, colorNames } = traditionalVocabulary;\n\n" + source.slice(end);
  const original = evaluate(source).paintChipNamer;
  const extracted = evaluate(replaced, vocabulary).paintChipNamer;
  const colors = allColors ? hexBytes : hexBytes.filter((_, value) => value % 17 === 0);
  let checked = 0;
  for (const red of colors) {
    for (const green of colors) {
      for (const blue of colors) {
        const hex = "#" + red + green + blue;
        const expected = original.generatePaintName(hex);
        const actual = extracted.generatePaintName(hex);
        if (actual !== expected) assert.equal(actual, expected, `Traditional output for ${hex}`);
        checked++;
      }
    }
  }
  for (const [hex, name] of Object.entries(vocabulary.anchors)) {
    assert.equal(original.generatePaintName(hex), name, `Baseline anchor ${hex}`);
    assert.equal(extracted.generatePaintName(hex), name, `JSON anchor ${hex}`);
    assert.equal(extracted.generatePaintName(`  ${hex.slice(1).toLowerCase()}  `), name, `Normalized anchor ${hex}`);
  }
  for (const invalid of ["", "#ABC", "zzzzzz", "#1234567"]) {
    assert.throws(() => original.generatePaintName(invalid), /Invalid hex color/);
    assert.throws(() => extracted.generatePaintName(invalid), /Invalid hex color/);
  }
  return checked;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const args = process.argv.slice(2);
  assert(args.length === 0 || (args.length === 1 && args[0] === "--all-colors"),
    "Usage: node tools/extract-traditional.mjs [--all-colors]");
  const source = readTaggedScript();
  const tables = extractTraditional(source);
  const checked = verifyTraditional(source, JSON.parse(JSON.stringify(tables)), args.includes("--all-colors"));
  await mkdir(new URL(".", output), { recursive: true });
  await writeImmutable(output, tables);
  const saved = JSON.parse(await readFile(output, "utf8"));
  assert.deepEqual(saved, tables);
  console.log(JSON.stringify({
    colorsChecked: checked,
    anchors: Object.keys(saved.anchors).length,
    neutralEntries: Object.values(saved.neutralNames).flat().length,
    chromaticEntries: Object.values(saved.colorNames).flatMap(Object.values).flat().length,
  }));
}
