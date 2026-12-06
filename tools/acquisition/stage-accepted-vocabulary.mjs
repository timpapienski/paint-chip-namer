import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdir, readFile } from "node:fs/promises";
import { join } from "node:path";
import { convertVocabulary, writeImmutable } from "../convert-vocabulary.mjs";

const [input, noticeDir, output] = process.argv.slice(2);
assert(input && noticeDir && output, "Usage: node tools/acquisition/stage-accepted-vocabulary.mjs <verified-inputs> <pinned-notices> <output>");
const read = async file => JSON.parse(await readFile(file, "utf8"));
const manifest = await read(join(noticeDir, "manifest.json"));
const sha = bytes => createHash("sha256").update(bytes).digest("hex");
const licenseFiles = {
  "Open English WordNet": "wordnet_LICENSE.md",
  "Princeton WordNet": "wordnet_WNDB_License.txt",
  "Carnegie Mellon Pronouncing Dictionary": "cmudict_LICENSE.txt",
};
for (const [file, digest] of Object.entries(manifest.files_sha256)) {
  assert.equal(sha(await readFile(join(noticeDir, file))), digest, file);
}
const licenses = await Promise.all(Object.entries(licenseFiles).map(async ([name, file]) => ({
  name, text: await readFile(join(noticeDir, file), "utf8"),
})));
const notices = {
  wordnet: manifest.wordnet.attribution,
  wordnetRelease: manifest.wordnet.release,
  wordnetCommit: manifest.wordnet.commit,
  wordnetSource: manifest.wordnet.source,
  wordnetLicense: manifest.wordnet.license_url,
  cmudict: manifest.cmudict.attribution,
  cmudictSource: manifest.cmudict.source,
  changes: manifest.changes,
  wordnetArchiveSha256: manifest.wordnet.archive_sha256,
  cmudictDataSha256: manifest.cmudict.data_sha256,
  cmudictPackageVersion: manifest.cmudict.package_version,
  licenses,
};
const definitions = [
  { id: "goth", file: "goth-normalized.json", version: "goth-1", artifact: "goth.json" },
  { id: "oxytocin", file: "oxytocin-revised-normalized.json", version: "oxytocin-1", artifact: "oxytocin.json" },
  { id: "associative", file: "associative-revised-normalized.json", version: "shared-associative-1", artifact: "shared.json" },
];
const expectedEdits = { "oxytocin": ["discus", "vacuum flask", "earthen", "bygone"],
  "associative": ["colonnade", "form", "bowl", "corkage", "host", "vacuum flask", "gramophone", "yo-yo"] };
const proof = {};
for (const { id, file, version, artifact } of definitions) {
  const { records, counts } = await read(join(input, file));
  const { bank, summary } = convertVocabulary(id, records, counts);
  assert.equal(summary.entries, 1000);
  assert.equal(summary.nouns, id === "associative" ? 1000 : 700);
  if (expectedEdits[id]) {
    const terms = new Set(records.map(record => record.entry));
    for (const term of expectedEdits[id]) assert(terms.has(term), term);
    for (const term of (id === "associative" ? ["thermos", "column", "bill", "Host"] : ["Frisbee", "thermos"])) {
      assert(!terms.has(term), term);
    }
  }
  const versionDir = join(output, version);
  const runtime = id === "associative" ? { associativeNouns: bank.nouns } : bank;
  await mkdir(versionDir, { recursive: true });
  await writeImmutable(join(versionDir, artifact), runtime);
  await writeImmutable(join(versionDir, "notices.json"), notices);
  proof[version] = { ...summary, [artifact]: sha(await readFile(join(versionDir, artifact))),
    "notices.json": sha(await readFile(join(versionDir, "notices.json"))) };
}
console.log(JSON.stringify(proof, null, 2));
