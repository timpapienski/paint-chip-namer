import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, readFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { compileFunction } from "node:vm";
import { convertVocabulary, writeImmutable } from "../convert-vocabulary.mjs";
import { readTaggedScript } from "../extract-traditional.mjs";

const read = async file => JSON.parse(await readFile(file, "utf8"));
const sha = bytes => createHash("sha256").update(bytes).digest("hex");

function enumerateClassifier() {
  const global = {};
  compileFunction(readTaggedScript(), ["globalThis", "document"])(global, undefined);
  const bytes = Array.from({ length: 256 }, (_, value) => value.toString(16).toUpperCase().padStart(2, "0"));
  const buckets = {};
  for (const red of bytes) {
    for (const green of bytes) {
      for (const blue of bytes) {
        const hex = "#" + red + green + blue;
        const { family, mood } = global.paintChipNamer.getColorTraits(hex);
        const key = family + ":" + mood;
        buckets[key] ??= { sample: hex, count: 0 };
        buckets[key].count++;
      }
    }
  }
  return buckets;
}

function verifyPerceptual(coverage, data) {
  const { bank, summary } = convertVocabulary("perceptual", data.records, data.counts);
  const entries = new Map(bank.modifiers.map(word => [word.text, word]));
  const expected = new Map();
  for (const [spelling, buckets] of Object.entries(data.assignments)) {
    assert.equal(new Set(buckets).size, buckets.length, spelling);
    assert(buckets.length && entries.has(spelling), spelling);
    for (const bucket of buckets) {
      if (!expected.has(bucket)) expected.set(bucket, []);
      expected.get(bucket).push(spelling);
    }
  }
  const observed = Object.keys(coverage);
  const fallbackFamilies = [...new Set(observed.map(bucket => bucket.split(":")[0]))].filter(family => family !== "neutral");
  assert.deepEqual([...expected.keys()].sort(), [...observed, ...fallbackFamilies].sort());
  assert.deepEqual(Object.keys(data.supplied_buckets).sort(), [...expected.keys()].sort());
  const pools = {};
  const assignments = Object.entries(data.supplied_buckets);
  const keyArrayOrderDifferences = new Set();
  for (const [bucket, pool] of assignments) {
    assert.deepEqual(pool.map(word => word.text).sort(), expected.get(bucket).slice().sort(), bucket);
    pools[bucket] = pool.map(word => {
      const actual = entries.get(word.text);
      for (const field of ["initial", "rhyme"]) {
        assert.deepEqual([...(word[field] ?? [])].sort(), [...(actual[field] ?? [])].sort(), word.text);
        if (JSON.stringify(word[field]) !== JSON.stringify(actual[field])) keyArrayOrderDifferences.add(word.text);
      }
      return actual;
    });
  }
  const sizes = observed.map(bucket => pools[bucket].length);
  const firstFallback = JSON.stringify(pools[fallbackFamilies[0]]);
  return {
    pools,
    stats: {
      ...summary, rgbInputs: Object.values(coverage).reduce((count, bucket) => count + bucket.count, 0),
      reachableExactBuckets: observed.length, exactBucketMinimum: Math.min(...sizes), exactBucketMaximum: Math.max(...sizes),
      fallbackFamilies: fallbackFamilies.length, identicalFallbackPools: fallbackFamilies.every(family => JSON.stringify(pools[family]) === firstFallback),
      fallbackPoolEntries: pools[fallbackFamilies[0]].length, membershipAssignments: assignments.reduce((count, [, pool]) => count + pool.length, 0),
      keyArrayOrderDifferences: [...keyArrayOrderDifferences],
    },
  };
}

async function createDrafts(dir, coverage) {
  const inputs = async name => read(join(dir, name + "-normalized.json"));
  const goth = await inputs("goth");
  const oxytocin = await inputs("oxytocin");
  const oxytocinProposal = await inputs("oxytocin-conditional");
  const associative = await inputs("associative");
  const associativeRevised = await inputs("associative-revised");
  const associativeProposal = await inputs("associative-conditional");
  const perceptual = await inputs("perceptual");
  const originalOxytocin = () => convertVocabulary("oxytocin", oxytocin.records, oxytocin.counts);
  assert.throws(originalOxytocin, /Duplicate spelling: ceramic/);
  const gothResult = convertVocabulary("goth", goth.records, goth.counts);
  const oxResult = convertVocabulary("oxytocin", oxytocinProposal.records, oxytocinProposal.counts);
  const assocResult = convertVocabulary("associative", associative.records, associative.counts);
  const assocRevised = convertVocabulary("associative", associativeRevised.records, associativeRevised.counts);
  const assocProposal = convertVocabulary("associative", associativeProposal.records, associativeProposal.counts);
  const perception = verifyPerceptual(coverage, perceptual);
  return {
    banks: {
      "goth.json": gothResult.bank,
      "oxytocin-conditional.json": oxResult.bank,
      "shared.json": { perceptualModifiers: perception.pools, associativeNouns: assocResult.bank.nouns },
      "shared-approved-edits.json": { perceptualModifiers: perception.pools, associativeNouns: assocRevised.bank.nouns },
      "shared-conditional.json": { perceptualModifiers: perception.pools, associativeNouns: assocProposal.bank.nouns },
    },
    stats: { goth: gothResult.summary, oxytocinConditional: oxResult.summary, perceptual: perception.stats,
      associative: assocResult.summary, associativeApprovedEdits: assocRevised.summary, associativeConditional: assocProposal.summary },
  };
}

async function main(dir, output) {
  assert(dir && output, "Usage: node tools/acquisition/review-vocabulary.mjs <audit-dir> <preview-output-dir>");
  const coverage = enumerateClassifier();
  await mkdir(output, { recursive: true });
  await writeImmutable(join(output, "classifier-buckets.json"), coverage);
  const first = await createDrafts(dir, coverage);
  const second = await createDrafts(dir, coverage);
  const hashes = {};
  for (const [filename, bank] of Object.entries(first.banks)) {
    const firstBytes = JSON.stringify(bank) + "\n";
    const secondBytes = JSON.stringify(second.banks[filename]) + "\n";
    assert.equal(firstBytes, secondBytes, filename);
    await writeImmutable(join(output, filename), bank);
    hashes[filename] = sha(await readFile(join(output, filename)));
  }
  const summary = { ...first.stats, draftSha256: hashes, oxytocinSubmittedConversion: "blocked by duplicate spellings", repeatConversion: "byte-identical" };
  await writeImmutable(join(output, "conversion-proof.json"), summary);
  console.log(JSON.stringify(summary, null, 2));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  await main(...process.argv.slice(2));
}
