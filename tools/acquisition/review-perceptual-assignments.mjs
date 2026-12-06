import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, readFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { convertVocabulary, writeImmutable } from "../convert-vocabulary.mjs";
import { verifyPerceptual } from "./review-vocabulary.mjs";

export function reviewPerceptualAssignments(data, classifier, edits) {
  const before = verifyPerceptual(classifier, data);
  assert.equal(before.stats.entries, 500);
  assert.equal(before.stats.reachableExactBuckets, 65);
  assert.equal(before.stats.rgbInputs, 16777216);

  function applyReassignments() {
    const assignments = structuredClone(data.assignments);
    const buckets = structuredClone(data.supplied_buckets);
    const { bank } = convertVocabulary("perceptual", data.records, data.counts);
    const byText = new Map(bank.modifiers.map(entry => [entry.text, entry]));
    const seen = new Set();
    const changes = edits.map(({ text, remove, add, rationale }) => {
      assert(!seen.has(text) && byText.has(text), text);
      assert(rationale && remove.length + add.length > 0, text);
      seen.add(text);
      const original = assignments[text];
      for (const bucket of remove) {
        assert(classifier[bucket] && original.includes(bucket), `${text}: ${bucket}`);
        buckets[bucket] = buckets[bucket].filter(word => word.text !== text);
      }
      for (const bucket of add) {
        assert(classifier[bucket] && !original.includes(bucket), `${text}: ${bucket}`);
        buckets[bucket].push(byText.get(text));
      }
      const next = [...original.filter(bucket => !remove.includes(bucket)), ...add];
      assert.equal(new Set(next).size, next.length, text);
      assert(next.some(bucket => classifier[bucket]), `No eligible exact bucket for ${text}`);
      assignments[text] = next;
      return { text, remove, add, retained: next.filter(bucket => !add.includes(bucket)), rationale };
    });
    const result = verifyPerceptual(classifier, { ...data, assignments, supplied_buckets: buckets });
    assert(result.stats.exactBucketMinimum >= 8, "At least eight distinct eligible modifiers are required in every exact bucket");
    for (const key of ["entries", "nouns", "adjectives", "withPronunciation", "withoutPronunciation", "alternatePronunciations",
      "graphDiscoveries", "reachableExactBuckets", "fallbackFamilies", "fallbackPoolEntries"]) {
      assert.equal(result.stats[key], before.stats[key], key);
    }
    for (const family of Object.keys(before.pools).filter(key => !key.includes(":"))) {
      assert.deepEqual(result.pools[family], before.pools[family], family);
    }
    return { assignments, changes, ...result };
  }

  const first = applyReassignments();
  const second = applyReassignments();
  assert.equal(JSON.stringify(first), JSON.stringify(second), "Independent reassignment runs differ");
  const minBuckets = Object.keys(classifier).filter(key => first.pools[key].length === first.stats.exactBucketMinimum).sort();
  const proof = {
    status: "Proposed perceptual reassignment pending final creative acceptance",
    before: before.stats,
    proposed: first.stats,
    entriesReassigned: first.changes.length,
    assignmentsRemoved: first.changes.reduce((count, edit) => count + edit.remove.length, 0),
    assignmentsAdded: first.changes.reduce((count, edit) => count + edit.add.length, 0),
    exactBucketsAtMinimum: minBuckets,
    changedEntries: first.changes,
    previewSha256: createHash("sha256").update(JSON.stringify({ perceptualModifiers: first.pools }) + "\n").digest("hex"),
    repeatConversion: "byte-identical",
  };
  return { assignments: first.assignments, pools: first.pools, proof };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const [inputFile, classifierFile, editsFile, output] = process.argv.slice(2);
  assert(inputFile && classifierFile && editsFile && output,
    "Usage: node tools/acquisition/review-perceptual-assignments.mjs <verified-perceptual> <classifier-evidence> <reassignments> <review-output>");
  const read = async path => JSON.parse(await readFile(path, "utf8"));
  const { assignments, proof } = reviewPerceptualAssignments(await read(inputFile), await read(classifierFile), await read(editsFile));
  await mkdir(output, { recursive: true });
  await writeImmutable(join(output, "perceptual-proposed-assignments.json"), assignments);
  await writeImmutable(join(output, "perceptual-reassignment-proof.json"), proof);
  console.log(JSON.stringify({ ...proof, changedEntries: undefined }, null, 2));
}
