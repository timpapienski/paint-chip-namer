import assert from "node:assert/strict";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const licenseFiles = {
  "Open English WordNet": "wordnet_LICENSE.md",
  "Princeton WordNet": "wordnet_WNDB_License.txt",
  "Carnegie Mellon Pronouncing Dictionary": "cmudict_LICENSE.txt",
};

function pronunciationKeys(entry, pronunciation) {
  const phones = pronunciation.arpabet.split(" ");
  assert(phones.every(phone => /^[A-Z]+[012]?$/.test(phone)), `Invalid ARPABET for ${entry}`);
  const unstressed = phones.map(phone => phone.replace(/[012]$/, ""));
  const lastStress = phones.findLastIndex(phone => /[12]$/.test(phone));
  const rhyme = lastStress < 0 ? null : unstressed.slice(lastStress).join(" ");
  assert.equal(pronunciation.initial_sound, unstressed[0], `Initial sound for ${entry}`);
  assert.equal(pronunciation.rhyme_key, rhyme, `Rhyme key for ${entry}`);
  assert.equal(pronunciation.syllable_count, phones.filter(phone => /[012]$/.test(phone)).length, `Syllables for ${entry}`);
  return { initial: unstressed[0], rhyme };
}

export function convertVocabulary(id, records, counts, nounAdjunctExclusions = []) {
  assert(/^[a-z][a-z0-9-]*$/.test(id), "Expected a stable dimension ID");
  assert(Array.isArray(records), "Expected an array of lexical records");
  assert(Array.isArray(nounAdjunctExclusions), "Expected an array of noun adjunct exclusions");
  const spellings = new Set();
  const nouns = [];
  const modifiers = [];
  const exclusions = new Set(nounAdjunctExclusions);
  const appliedExclusions = new Set();
  const summary = { entries: records.length, nouns: 0, adjectives: 0, withPronunciation: 0,
    withoutPronunciation: 0, alternatePronunciations: 0, multipleInitialKeys: 0,
    multipleRhymeKeys: 0, graphDiscoveries: 0 };

  for (const record of records) {
    const { entry, pos, grammatical_category: category, pronunciations, selection } = record;
    assert(typeof entry === "string" && entry.length && entry === entry.trim(), "Invalid spelling");
    const spelling = entry.normalize("NFC").toLowerCase();
    assert(!spellings.has(spelling), `Duplicate spelling: ${entry}`);
    spellings.add(spelling);
    const noun = pos === "n" && category === "noun";
    assert(noun || (["a", "s"].includes(pos) && category === "adjective"), `Unexpected lexical class for ${entry}`);
    assert(record.lexical_source && record.territory && record.sense_keys?.length &&
      record.sense_keys.length === record.synset_ids?.length, `Incomplete source provenance for ${entry}`);
    assert(["graph discovery", "editorial seed matched to source"].includes(selection), `Unknown selection source for ${entry}`);
    if (selection === "graph discovery") {
      assert(Object.values(record.graph_path ?? {}).length && record.graph_path.target_synset, `Missing graph path for ${entry}`);
      summary.graphDiscoveries++;
    }

    assert(Array.isArray(pronunciations), `Missing pronunciation array for ${entry}`);
    const initial = new Set();
    const rhyme = new Set();
    for (const pronunciation of pronunciations) {
      const keys = pronunciationKeys(entry, pronunciation);
      initial.add(keys.initial);
      if (keys.rhyme) rhyme.add(keys.rhyme);
    }
    if (pronunciations.length) summary.withPronunciation++;
    if (pronunciations.length > 1) summary.alternatePronunciations++;
    if (initial.size > 1) summary.multipleInitialKeys++;
    if (rhyme.size > 1) summary.multipleRhymeKeys++;

    const item = { text: entry };
    if (initial.size) item.initial = [...initial];
    if (rhyme.size) item.rhyme = [...rhyme];
    if (noun) {
      nouns.push(item);
      if (exclusions.has(entry)) appliedExclusions.add(entry);
    }
    if (!noun || !exclusions.has(entry)) modifiers.push(item);
  }

  assert.equal(appliedExclusions.size, exclusions.size, "Every adjunct exclusion must name a source noun");
  summary.nouns = nouns.length;
  summary.adjectives = records.length - summary.nouns;
  summary.withoutPronunciation = records.length - summary.withPronunciation;
  summary.nounAdjuncts = summary.nouns - appliedExclusions.size;
  summary.modifiers = modifiers.length;
  assert.equal(summary.entries, counts.total, "Total source records");
  assert.equal(summary.nouns, counts.categories.noun, "Source nouns");
  assert.equal(summary.adjectives, counts.categories.adjective, "Source adjectives");
  assert.equal(summary.withPronunciation, counts.exact_pronunciation_entries, "Records with pronunciations");
  assert.equal(summary.withoutPronunciation, counts.missing_pronunciation_entries, "Records without pronunciations");
  assert.equal(summary.graphDiscoveries, counts.graph_discoveries, "Graph discoveries");
  assert.equal(summary.entries - summary.graphDiscoveries, counts.editorial_seed_matches, "Editorial seed matches");
  return { bank: { id, modifiers, nouns }, summary };
}

export async function writeImmutable(path, value) {
  const json = JSON.stringify(value) + "\n";
  try {
    await writeFile(path, json, { flag: "wx" });
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    assert.equal(await readFile(path, "utf8"), json, `Existing bundle differs at ${path}. Use a new version directory.`);
  }
}

async function convertPackage(id, sourceDir, versionDir) {
  assert(id && sourceDir && versionDir, "Usage: node tools/convert-vocabulary.mjs <dimension-id> <source-dir> <version-dir>");
  const readJson = async file => JSON.parse(await readFile(join(sourceDir, file), "utf8"));
  const records = await readJson(`${id}_vocabulary.json`);
  const counts = await readJson("counts.json");
  const config = await readJson("conversion.json");
  const { bank, summary } = convertVocabulary(id, records, counts, config.nounAdjunctExclusions);
  const licenses = await Promise.all(Object.entries(licenseFiles).map(async ([name, file]) => ({
    name, text: await readFile(join(sourceDir, file), "utf8"),
  })));
  await mkdir(versionDir, { recursive: true });
  await writeImmutable(join(versionDir, "notices.json"), {
    ...config.attribution,
    wordnetArchiveSha256: counts.wordnet_archive_sha256,
    cmudictDataSha256: counts.cmudict_data_sha256,
    cmudictPackageVersion: counts.cmudict_package_version,
    licenses,
  });
  await writeImmutable(join(versionDir, `${id}.json`), bank);
  console.log(JSON.stringify(summary, null, 2));
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await convertPackage(...process.argv.slice(2));
}
