import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { runInNewContext } from "node:vm";
import { createExperimentalNamer, createTraditionalNamer, getColorTraits, lexicalKey, vocabularyBundleVersion, vocabularyDirectory } from "../naming.mjs";
import { convertVocabulary } from "./convert-vocabulary.mjs";
import { collectTrace, createTraceGenerator } from "./trace-name.mjs";
import { extractTraditional, readTaggedScript, verifyTraditional } from "./extract-traditional.mjs";

const read = (relativePath, encoding) => readFile(new URL(relativePath, import.meta.url), encoding);
const readJson = async path => JSON.parse(await read(path, "utf8"));

test("baseline bytes and click-to-name behavior match the extracted release", async () => {
  const expected = {
    "index.html": "1dfba7c0943265fdcd63ab5050075ec1679453da79abba3bc11c9e19a8bb1862",
    "style.css": "3c9230dcb6600e01dcbfb0320aa305ed41e85fc2cae3abae3d28e33443338278",
    "script.js": "b8c26d7bcedcdf7faf6be12087c04a295c0b7a73a3556207a9358bdb9bbe9aef",
  };
  const root = fileURLToPath(new URL("../", import.meta.url));
  const tagged = file => execFileSync("git", ["show", "v1.0.0:" + file], { cwd: root });
  for (const [file, digest] of Object.entries(expected)) {
    assert.equal(createHash("sha256").update(tagged(file)).digest("hex"), digest, file);
  }
  const html = tagged("index.html").toString("utf8");
  assert.match(html, /href="style.css"/);
  assert.match(html, /src="script.js" defer/);
  const element = () => ({
    textContent: "", events: {},
    addEventListener(event, listener) { this.events[event] = listener; },
  });
  const picker = { ...element(), value: /id="colorPicker"[^>]*value="([^"]+)"/.exec(html)[1] };
  const name = element();
  const button = element();
  const hex = element();
  const controls = { "#colorPicker": picker, "#nameButton": button, "#resultName": name, "#hexValue": hex };
  const swatch = {};
  let ready;
  const document = {
    addEventListener(event, listener) { assert.equal(event, "DOMContentLoaded"); ready = listener; },
    querySelector(selector) { return controls[selector]; },
    documentElement: { style: { setProperty(property, value) { swatch[property] = value; } } },
  };
  runInNewContext(tagged("script.js").toString("utf8"), { document });
  ready();
  assert.equal(hex.textContent, "#FFAD42");
  assert.equal(name.textContent, "");
  button.events.click();
  assert.equal(name.textContent, "Fuzzy Navel");
  picker.value = "#808080";
  picker.events.input();
  assert.equal(swatch["--selected-color"], "#808080");
  assert.equal(hex.textContent, "#808080");
  assert.equal(name.textContent, "");
  button.events.click();
  assert.equal(name.textContent, "Pencil Smudge");
});

test("Traditional JSON preserves the tagged vocabulary, ordering and naming behavior", async () => {
  const source = readTaggedScript();
  const json = await read("../vocabulary/runtime/traditional-v1.0.0/traditional.json", "utf8");
  assert.equal(json, JSON.stringify(extractTraditional(source)) + "\n");
  assert.equal(verifyTraditional(source, JSON.parse(json)), 4096);
});

test("frozen vocabulary files match the signed-off preflight hashes", async () => {
  const proof = await readJson("../vocabulary/review/v1.1-acquisition-review/accepted/frozen-bundle-proof.json");
  assert.equal(vocabularyBundleVersion, proof.bundleVersion);
  for (const [file, expected] of Object.entries(proof.files)) {
    const bytes = await readFile(new URL(file, vocabularyDirectory));
    assert.equal(bytes.length, expected.bytes, file);
    assert.equal(createHash("sha256").update(bytes).digest("hex"), expected.sha256, file);
  }
});

test("v1.1 Traditional matches the tagged naming implementation", async t => {
  const vocabulary = JSON.parse(await readFile(new URL("traditional.json", vocabularyDirectory), "utf8"));
  const exhaustive = process.env.PAINT_FICTION_EXHAUSTIVE === "1";
  const compared = verifyTraditional(readTaggedScript(), vocabulary, exhaustive, createTraditionalNamer(vocabulary));
  assert.equal(compared, exhaustive ? 16_777_216 : 4_096);
  t.diagnostic(`${compared.toLocaleString("en-US")} RGB colors compared with zero mismatches`);
});

test("Grunge conversion is stable and keeps adjuncts and pronunciation variants", async () => {
  const source = "../vocabulary/source/grunge/";
  const records = await readJson(source + "grunge_vocabulary.json");
  const counts = await readJson(source + "counts.json");
  const { bank, summary } = convertVocabulary("grunge", records, counts);
  const review = "../vocabulary/runtime/grunge-review-1/";
  assert.equal(await read(review + "grunge.json", "utf8"), JSON.stringify(bank) + "\n");
  assert.deepEqual(bank.modifiers.map(word => word.text), records.map(record => record.entry));
  assert.deepEqual(bank.nouns.map(word => word.text), records.filter(record => record.pos === "n").map(record => record.entry));
  assert.equal(summary.entries, 1000);
  assert.equal(summary.nounAdjuncts, 700);
  assert.equal(summary.withoutPronunciation, 370);
  assert.equal(summary.alternatePronunciations, 45);
  assert.deepEqual(bank.nouns.find(word => word.text === "backlog").rhyme, ["AA G", "AO G"]);
  assert.deepEqual(bank.nouns.find(word => word.text === "bad check"), { text: "bad check" });
  const excluded = convertVocabulary("grunge", records, counts, ["backlog"]).bank;
  assert(excluded.nouns.some(word => word.text === "backlog"));
  assert(!excluded.modifiers.some(word => word.text === "backlog"));
  const notices = await readJson(review + "notices.json");
  for (const [index, file] of ["wordnet_LICENSE.md", "wordnet_WNDB_License.txt", "cmudict_LICENSE.txt"].entries()) {
    assert.equal(notices.licenses[index].text, await read(source + file, "utf8"));
  }
});

test("diagnostic emits the input, pairing, requested preference, outcome, name and version", async () => {
  const base = { semanticPairing: "perceptual+dimensional", name: "Dusty Drum", vocabularyBundleVersion: "fixture-1" };
  const words = { modifier: "Dusty", noun: "Drum" };
  for (const [preference, outcome] of [
    ["unrestricted", "unrestricted"], ["alliteration", "satisfied"], ["exact-rhyme", "fallback"],
  ]) {
    const trace = { ...base, requestedPhoneticPreference: preference, phoneticOutcome: outcome };
    const result = await collectTrace("808080", "grunge", input => {
      assert.deepEqual(input, { color: "#808080", dimension: "grunge" });
      return { ...trace, ...words };
    });
    assert.deepEqual(result, { color: "#808080", dimension: "grunge", ...trace });
  }
  await assert.rejects(collectTrace("#808080", "grunge", () => ({
    ...base, ...words, requestedPhoneticPreference: "exact-rhyme", phoneticOutcome: "unrestricted",
  })), /Phonetic outcome/);
});

test("experimental diagnostics reject identical lexical entries", async () => {
  for (const [requestedPhoneticPreference, phoneticOutcome] of [
    ["unrestricted", "unrestricted"], ["alliteration", "satisfied"], ["exact-rhyme", "fallback"],
  ]) {
    await assert.rejects(collectTrace("#808080", "grunge", () => ({
      semanticPairing: "dimensional+dimensional", modifier: " back  yard ", noun: "Back Yard",
      requestedPhoneticPreference, phoneticOutcome, name: "Back Yard Back Yard", vocabularyBundleVersion: "fixture-1",
    })), /must use distinct words/);
  }
});

test("all four experimental generators honor roles, phonetics, seed normalization and release weights", async t => {
  const readBank = async name => JSON.parse(await readFile(new URL(`${name}.json`, vocabularyDirectory), "utf8"));
  const shared = await readBank("shared");
  const pairings = ["perceptual+dimensional", "dimensional+dimensional", "dimensional+associative"];
  const preferences = ["unrestricted", "alliteration", "exact-rhyme"];
  const hasMatch = (modifier, noun, key) => (modifier[key] ?? []).some(value => noun[key]?.includes(value));

  for (const dimension of ["grunge", "goth", "oxytocin", "steam-punk"]) {
    const bank = await readBank(dimension);
    const generateTrace = await createTraceGenerator(dimension);
    const replay = createExperimentalNamer(bank, shared);
    const indexed = new Map();
    const locateWord = (pool, text) => {
      if (!indexed.has(pool)) indexed.set(pool, new Map(pool.map(word => [word.text, word])));
      return indexed.get(pool).get(text);
    };
    const pairingCounts = [0, 0, 0];
    const preferenceCounts = [0, 0, 0];
    const outcomes = { unrestricted: 0, satisfied: 0, fallback: 0 };
    const satisfied = new Set();
    let colors = 0;

    for (let rgb = 0; rgb <= 0xffffff; rgb += 4093) {
      const color = `#${rgb.toString(16).toUpperCase().padStart(6, "0")}`;
      const trace = generateTrace({ color });
      const { semanticPairing, requestedPhoneticPreference, phoneticOutcome } = await collectTrace(color, dimension, () => trace);
      assert.deepEqual(trace, { ...replay(`  ${color.slice(1).toLowerCase()}  `), vocabularyBundleVersion });

      const { family, mood } = getColorTraits(color);
      const modifiers = semanticPairing === pairings[0] ? shared.perceptualModifiers[`${family}:${mood}`] : bank.modifiers;
      const nouns = semanticPairing === pairings[2] ? shared.associativeNouns : bank.nouns;
      const modifier = locateWord(modifiers, trace.modifier);
      const noun = locateWord(nouns, trace.noun);
      assert(modifier && noun, `${dimension} ${color} used a word outside its selected role`);
      const key = requestedPhoneticPreference === "alliteration" ? "initial" : "rhyme";
      if (phoneticOutcome === "satisfied") {
        assert(hasMatch(modifier, noun, key), `${dimension} ${color} did not satisfy ${requestedPhoneticPreference}`);
        satisfied.add(requestedPhoneticPreference);
      } else if (phoneticOutcome === "fallback") {
        assert(!modifiers.some(a => nouns.some(b => lexicalKey(a.text) !== lexicalKey(b.text) && hasMatch(a, b, key))),
          `${dimension} ${color} fell back despite an eligible match`);
      }

      pairingCounts[pairings.indexOf(semanticPairing)]++;
      preferenceCounts[preferences.indexOf(requestedPhoneticPreference)]++;
      outcomes[phoneticOutcome]++;
      colors++;
    }

    for (const [counts, weights] of [[pairingCounts, [0.35, 0.45, 0.20]], [preferenceCounts, [0.65, 0.25, 0.10]]]) {
      counts.forEach((count, index) => assert(Math.abs(count / colors - weights[index]) < 0.025, `${dimension} weights: ${counts}`));
    }
    assert.deepEqual(satisfied, new Set(["alliteration", "exact-rhyme"]), dimension);
    if (dimension === "grunge") assert(outcomes.fallback > 0, "Expected an exact-rhyme fallback in the frozen bank");
    t.diagnostic(`${dimension}: ${colors} colors, pairings ${pairingCounts.join("/")}, requests ${preferenceCounts.join("/")}, outcomes ${JSON.stringify(outcomes)}`);
  }
});

test("generator excludes normalized duplicates from unrestricted, matching and fallback picks", () => {
  const modifier = { text: "CAFE\u0301   DOOR", initial: ["S", "K"], rhyme: ["OO"] };
  const duplicate = { text: " café door ", initial: ["K"], rhyme: ["OO"] };
  const missingPhonetics = { text: "bucket" };
  const alternative = { text: "candle", initial: ["K"] };
  const generate = nouns => createExperimentalNamer({ id: "grunge", modifiers: [modifier], nouns }, {});
  const unrestricted = generate([duplicate, missingPhonetics])("#2E86AB");
  assert.equal(unrestricted.phoneticOutcome, "unrestricted");
  assert.equal(unrestricted.noun, "bucket");

  const alliteration = generate([duplicate, missingPhonetics, alternative])("#000002");
  assert.equal(alliteration.requestedPhoneticPreference, "alliteration");
  assert.equal(alliteration.phoneticOutcome, "satisfied");
  assert.equal(alliteration.noun, "candle");

  const rhyme = generate([duplicate, missingPhonetics])("#FFAD42");
  assert.equal(rhyme.requestedPhoneticPreference, "exact-rhyme");
  assert.equal(rhyme.phoneticOutcome, "fallback");
  assert.equal(rhyme.semanticPairing, "dimensional+dimensional");
  assert.equal(rhyme.noun, "bucket");
});

test("perceptual lookup prefers the exact bucket, then family, then the dimensional pairing", () => {
  const color = "#CBF9BA";
  const { family, mood } = getColorTraits(color);
  const bucket = `${family}:${mood}`;
  const bank = { id: "grunge", modifiers: [{ text: "smudged" }], nouns: [{ text: "grease" }] };
  const exact = [{ text: "washed" }];
  const generic = [{ text: "pale" }];
  for (const [perceptualModifiers, pairing, modifier] of [
    [{ [bucket]: exact, [family]: generic }, "perceptual+dimensional", "washed"],
    [{ [bucket]: [], [family]: generic }, "perceptual+dimensional", "pale"],
    [{}, "dimensional+dimensional", "smudged"],
  ]) {
    const result = createExperimentalNamer(bank, { perceptualModifiers })(color);
    assert.equal(result.semanticPairing, pairing);
    assert.equal(result.modifier, modifier);
    assert.equal(result.noun, "grease");
  }
});
