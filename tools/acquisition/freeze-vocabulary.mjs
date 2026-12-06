import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, readdir, readFile } from "node:fs/promises";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { convertVocabulary, writeImmutable } from "../convert-vocabulary.mjs";
import { extractTraditional, readTaggedScript } from "../extract-traditional.mjs";
import { reviewPerceptualAssignments } from "./review-perceptual-assignments.mjs";
import { enumerateClassifier } from "./review-vocabulary.mjs";

const root = fileURLToPath(new URL("../../", import.meta.url));
const runtime = "vocabulary/runtime";
const review = "vocabulary/review/v1.1-acquisition-review";
const accepted = review + "/accepted";
const targeted = review + "/perceptual-targeted-review";
const noticeSource = review + "/source-notices";
const version = "v1.1-vocabulary-1";
const [output = join(root, runtime, version), flag, ...extra] = process.argv.slice(2);
assert(!extra.length && (!flag || flag === "--verify-classifier"),
  "Usage: node tools/acquisition/freeze-vocabulary.mjs [output-directory] [--verify-classifier]");
const target = resolve(output);
const read = async file => JSON.parse(await readFile(join(root, file), "utf8"));
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const serialize = value => JSON.stringify(value) + "\n";
const digest = value => sha(serialize(value));
const measureCount = (buckets, match) => Object.keys(buckets).filter(match).length;
const assets = {};

async function verifyStaged(file, value) {
  assert.deepEqual(await read(file), value, file);
  assert.equal(await readFile(join(root, file), "utf8"), serialize(value), file);
}

const traditional = extractTraditional(readTaggedScript());
await verifyStaged(runtime + "/traditional-v1.0.0/traditional.json", traditional);
assert.equal(Object.keys(traditional.anchors).length, 5);
assert.equal(Object.values(traditional.neutralNames).flat().length, 30);
assert.equal(Object.values(traditional.colorNames).flatMap(Object.values).flat().length, 300);
assets["traditional.json"] = traditional;

const dimensions = [
  ["grunge", "grunge-review-1", "vocabulary/source/grunge/grunge_vocabulary.json", "vocabulary/source/grunge/counts.json"],
  ["goth", "goth-1", accepted + "/goth-normalized.json"],
  ["oxytocin", "oxytocin-1", accepted + "/oxytocin-revised-normalized.json"],
  ["steam-punk", "steam-punk-1", "vocabulary/source/steam-punk/steam-punk_vocabulary.json", "vocabulary/source/steam-punk/counts.json"],
];
const verified = {};
for (const [id, staged, recordsFile, countsFile] of dimensions) {
  const input = await read(recordsFile);
  const { bank, summary } = convertVocabulary(id, input.records ?? input, countsFile ? await read(countsFile) : input.counts);
  assert.equal(summary.entries, 1000, id);
  assert.equal(summary.nouns, 700, id);
  assert.equal(summary.adjectives, 300, id);
  await verifyStaged(runtime + "/" + staged + "/" + id + ".json", bank);
  assets[id + ".json"] = bank;
  verified[id] = summary;
}

const associative = await read(accepted + "/associative-revised-normalized.json");
const associativeResult = convertVocabulary("associative", associative.records, associative.counts);
assert.equal(associativeResult.summary.nouns, 1000);
assert.equal(associativeResult.summary.adjectives, 0);
const associativeNouns = associativeResult.bank.nouns;
await verifyStaged(runtime + "/shared-associative-1/shared.json", { associativeNouns });

const classifier = await read(review + "/classifier-buckets.json");
if (flag === "--verify-classifier") assert.deepEqual(enumerateClassifier(), classifier, "Exhaustive classifier evidence changed");
const { assignments, pools, proof } = reviewPerceptualAssignments(
  await read(accepted + "/perceptual-normalized.json"),
  classifier,
  await read(targeted + "/perceptual-reassignments.json"),
);
assert.deepEqual(assignments, await read(targeted + "/perceptual-proposed-assignments.json"));
assert.deepEqual(proof, await read(targeted + "/perceptual-reassignment-proof.json"));
assert.equal(measureCount(pools, key => key.includes(":")), 65);
assert.equal(measureCount(pools, key => !key.includes(":")), 10);
assert.equal(new Set(Object.values(pools).flatMap(pool => pool.map(word => word.text))).size, 500);
assert.equal(proof.proposed.exactBucketMinimum, 8);
assets["shared.json"] = { perceptualModifiers: pools, associativeNouns };

const manifest = await read(noticeSource + "/manifest.json");
for (const [file, hash] of Object.entries(manifest.files_sha256)) {
  assert.equal(sha(await readFile(join(root, noticeSource, file))), hash, file);
}
const notices = await read(runtime + "/shared-associative-1/notices.json");
assert.equal(notices.wordnetArchiveSha256, manifest.wordnet.archive_sha256);
assert.equal(notices.cmudictDataSha256, manifest.cmudict.data_sha256);
assert.deepEqual(notices.licenses.map(license => license.text), await Promise.all(
  ["wordnet_LICENSE.md", "wordnet_WNDB_License.txt", "cmudict_LICENSE.txt"].map(file => readFile(join(root, noticeSource, file), "utf8")),
));
assets["notices.json"] = notices;

await mkdir(target, { recursive: true });
for (const [filename, value] of Object.entries(assets)) await writeImmutable(join(target, filename), value);
assert.deepEqual((await readdir(target)).sort(), Object.keys(assets).sort(), "Expected exactly the frozen vocabulary files");
for (const [filename, value] of Object.entries(assets)) {
  assert.equal(sha(await readFile(join(target, filename))), digest(value), filename);
}
console.log(JSON.stringify({
  bundleVersion: version,
  traditional: { anchors: 5, neutralEntries: 30, chromaticEntries: 300, originalTableOrder: true },
  dimensions: verified, sharedAssociative: associativeResult.summary, sharedPerceptual: proof.proposed,
  wordnetArchiveSha256: manifest.wordnet.archive_sha256, cmudictDataSha256: manifest.cmudict.data_sha256,
  files: Object.fromEntries(Object.entries(assets).map(([file, value]) => [file, { sha256: digest(value), bytes: Buffer.byteLength(serialize(value)) }])),
}, null, 2));
