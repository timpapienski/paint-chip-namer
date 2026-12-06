import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { runInNewContext } from "node:vm";
import { convertVocabulary } from "./convert-vocabulary.mjs";
import { collectTrace } from "./trace-name.mjs";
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
