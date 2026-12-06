import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { createExperimentalNamer, createTraditionalNamer, lexicalKey, vocabularyBundleVersion, vocabularyDirectory } from "../naming.mjs";

const pairings = ["perceptual+dimensional", "dimensional+dimensional", "dimensional+associative"];
const preferences = ["unrestricted", "alliteration", "exact-rhyme"];

export async function collectTrace(hex, dimension, generateTrace) {
  assert(/^#?[0-9a-f]{6}$/i.test(hex), "Expected a six-digit hex color");
  const color = "#" + hex.replace(/^#/, "").toUpperCase();
  assert(/^[a-z][a-z0-9-]*$/.test(dimension), "Expected a stable dimension ID");
  const trace = await generateTrace({ color, dimension });
  const { semanticPairing, requestedPhoneticPreference, phoneticOutcome, name, vocabularyBundleVersion } = trace;
  assert(typeof name === "string" && name.trim(), "Missing generated name");
  assert(typeof vocabularyBundleVersion === "string" && vocabularyBundleVersion.trim(), "Missing vocabulary bundle version");
  if (dimension === "traditional") {
    assert.equal(semanticPairing, "traditional");
    assert.equal(requestedPhoneticPreference, null);
    assert.equal(phoneticOutcome, "not-applicable");
  } else {
    assert([trace.modifier, trace.noun].every(word => typeof word === "string" && word.trim()), "Missing selected modifier or noun");
    assert.notEqual(lexicalKey(trace.modifier), lexicalKey(trace.noun), "Experimental pairings must use distinct words");
    assert(pairings.includes(semanticPairing), "Unknown semantic pairing");
    assert(preferences.includes(requestedPhoneticPreference), "Unknown phonetic preference");
    const outcomes = requestedPhoneticPreference === "unrestricted" ? ["unrestricted"] : ["satisfied", "fallback"];
    assert(outcomes.includes(phoneticOutcome), "Phonetic outcome does not match the requested preference");
  }
  return { color, dimension, semanticPairing, requestedPhoneticPreference, phoneticOutcome, name, vocabularyBundleVersion };
}

const readBank = async name => JSON.parse(await readFile(new URL(`${name}.json`, vocabularyDirectory), "utf8"));

export async function createTraceGenerator(dimension) {
  assert(["traditional", "grunge", "goth", "oxytocin", "steam-punk"].includes(dimension), `Unknown dimension: ${dimension}`);
  if (dimension === "traditional") {
    const generate = createTraditionalNamer(await readBank(dimension));
    return ({ color }) => ({
      semanticPairing: "traditional",
      requestedPhoneticPreference: null,
      phoneticOutcome: "not-applicable",
      name: generate(color),
      vocabularyBundleVersion,
    });
  }

  const [bank, shared] = await Promise.all([readBank(dimension), readBank("shared")]);
  const generate = createExperimentalNamer(bank, shared);
  return ({ color }) => ({ ...generate(color), vocabularyBundleVersion });
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [hex, dimension, adapter] = process.argv.slice(2);
  assert(hex && dimension, 'Usage: node tools/trace-name.mjs "#808080" grunge [adapter.mjs]');
  const generateTrace = adapter ? (await import(pathToFileURL(resolve(adapter)).href)).generateTrace : await createTraceGenerator(dimension);
  assert.equal(typeof generateTrace, "function", "The adapter must export generateTrace");
  console.log(JSON.stringify(await collectTrace(hex, dimension, generateTrace), null, 2));
}
