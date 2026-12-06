export const vocabularyBundleVersion = "v1.1-vocabulary-1";
export const vocabularyDirectory = new URL(`./vocabulary/runtime/${vocabularyBundleVersion}/`, import.meta.url);

function normalizeHex(hex) {
  const cleaned = hex.trim().replace(/^#/, "").toUpperCase();
  if (!/^[0-9A-F]{6}$/.test(cleaned)) {
    throw new Error("Invalid hex color");
  }

  return `#${cleaned}`;
}

function hexToRgb(hex) {
  const normalized = normalizeHex(hex);
  return {
    red: parseInt(normalized.slice(1, 3), 16),
    green: parseInt(normalized.slice(3, 5), 16),
    blue: parseInt(normalized.slice(5, 7), 16),
  };
}

function rgbToHsl(red, green, blue) {
  const r = red / 255;
  const g = green / 255;
  const b = blue / 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const delta = max - min;
  const lightness = (max + min) / 2;
  let hue = 0;
  let saturation = 0;

  if (delta !== 0) {
    saturation = delta / (1 - Math.abs(2 * lightness - 1));

    if (max === r) {
      hue = 60 * (((g - b) / delta) % 6);
    } else if (max === g) {
      hue = 60 * ((b - r) / delta + 2);
    } else {
      hue = 60 * ((r - g) / delta + 4);
    }
  }

  if (hue < 0) {
    hue += 360;
  }

  return {
    hue,
    saturation,
    lightness,
    value: max,
  };
}

function neutralThreshold(lightness) {
  return lightness < 0.18 || lightness > 0.9 ? 0.18 : 0.12;
}

function neutralBucket(lightness) {
  if (lightness > 0.93) return "white";
  if (lightness > 0.72) return "pale";
  if (lightness > 0.38) return "mid";
  if (lightness > 0.12) return "deep";
  return "black";
}

function hueFamily(hue) {
  if (hue >= 345 || hue < 12) return "red";
  if (hue < 25) return "coral";
  if (hue < 45) return "orange";
  if (hue < 75) return "yellow";
  if (hue < 100) return "lime";
  if (hue < 160) return "green";
  if (hue < 195) return "teal";
  if (hue < 255) return "blue";
  if (hue < 300) return "violet";
  return "magenta";
}

function moodBucket({ saturation, lightness, value }) {
  if (lightness >= 0.78) return "pale";
  if (lightness <= 0.18) return "dark";
  if (lightness <= 0.36) return "deep";
  if (saturation <= 0.34) return "muted";
  if (saturation >= 0.68 && value >= 0.62) return "bright";
  return "classic";
}

function hashSeed(text) {
  let hash = 2166136261;

  for (let index = 0; index < text.length; index += 1) {
    hash ^= text.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }

  return hash >>> 0;
}

function pickName(names, seed) {
  return names[hashSeed(seed) % names.length];
}

export function getColorTraits(hex) {
  const normalized = normalizeHex(hex);
  const rgb = hexToRgb(normalized);
  const hsl = rgbToHsl(rgb.red, rgb.green, rgb.blue);

  if (hsl.saturation < neutralThreshold(hsl.lightness)) {
    return {
      hex: normalized,
      family: "neutral",
      mood: neutralBucket(hsl.lightness),
      ...rgb,
      ...hsl,
    };
  }

  return {
    hex: normalized,
    family: hueFamily(hsl.hue),
    mood: moodBucket(hsl),
    ...rgb,
    ...hsl,
  };
}

export function createTraditionalNamer({ anchors, neutralNames, colorNames }) {
  return function generatePaintName(hex) {
    const traits = getColorTraits(hex);

    if (anchors[traits.hex]) {
      return anchors[traits.hex];
    }

    if (traits.family === "neutral") {
      return pickName(neutralNames[traits.mood], `${traits.hex}:neutral:${traits.mood}`);
    }

    return pickName(colorNames[traits.family][traits.mood], `${traits.hex}:${traits.family}:${traits.mood}`);
  };
}

export function lexicalKey(word) {
  return word.normalize("NFC").trim().replace(/\s+/gu, " ").toLowerCase();
}

function appendIndex(indexByKey, key, index) {
  if (!indexByKey.has(key)) indexByKey.set(key, []);
  indexByKey.get(key).push(index);
}

function createPairPool(modifiers, nouns, phoneticKey) {
  const lexicalIndexes = new Map();
  const phoneticIndexes = new Map();
  nouns.forEach((noun, index) => {
    appendIndex(lexicalIndexes, lexicalKey(noun.text), index);
    for (const key of noun[phoneticKey] ?? []) appendIndex(phoneticIndexes, key, index);
  });

  let size = 0;
  const rows = [];
  for (const modifier of modifiers) {
    const excluded = lexicalIndexes.get(lexicalKey(modifier.text)) ?? [];
    let matches;
    let count = nouns.length - excluded.length;
    if (phoneticKey) {
      const indexes = new Set();
      for (const key of modifier[phoneticKey] ?? []) {
        for (const index of phoneticIndexes.get(key) ?? []) indexes.add(index);
      }
      for (const index of excluded) indexes.delete(index);
      matches = [...indexes].sort((a, b) => a - b);
      count = matches.length;
    }
    if (count) {
      rows.push({ modifier, excluded, matches, start: size, end: size + count });
      size += count;
    }
  }

  return seed => {
    if (!size) return null;
    const index = hashSeed(seed) % size;
    const row = rows.find(candidate => index < candidate.end);
    let nounIndex = index - row.start;
    if (row.matches) {
      nounIndex = row.matches[nounIndex];
    } else {
      // The unrestricted row is the full noun list with identical entries skipped.
      for (const excludedIndex of row.excluded) {
        if (excludedIndex > nounIndex) break;
        nounIndex++;
      }
    }
    return { modifier: row.modifier.text, noun: nouns[nounIndex].text };
  };
}

const perceptualPairing = "perceptual+dimensional";
const dimensionalPairing = "dimensional+dimensional";
const associativePairing = "dimensional+associative";
const phoneticKeys = { alliteration: "initial", "exact-rhyme": "rhyme" };

function displayWord(word) {
  return word.replace(/(^|[\s-])(\p{L})/gu, (_, prefix, letter) => prefix + letter.toUpperCase());
}

export function createExperimentalNamer(bank, shared) {
  const pairPools = new WeakMap();

  function pickPair(modifiers, nouns, preference, seed) {
    if (!pairPools.has(modifiers)) pairPools.set(modifiers, new WeakMap());
    const byNounPool = pairPools.get(modifiers);
    if (!byNounPool.has(nouns)) byNounPool.set(nouns, new Map());
    const byPreference = byNounPool.get(nouns);
    if (!byPreference.has(preference)) {
      byPreference.set(preference, createPairPool(modifiers, nouns, phoneticKeys[preference]));
    }
    return byPreference.get(preference)(seed);
  }

  return function generateExperimentalName(hex) {
    const traits = getColorTraits(hex);
    const seed = `${traits.hex}:${bank.id}:${vocabularyBundleVersion}`;
    const semanticRoll = hashSeed(`${seed}:semantic`) % 100;
    const phoneticRoll = hashSeed(`${seed}:phonetic`) % 100;
    const requestedPhoneticPreference = phoneticRoll < 65 ? "unrestricted" : phoneticRoll < 90 ? "alliteration" : "exact-rhyme";

    let modifiers = bank.modifiers;
    let nouns = bank.nouns;
    let semanticPairing = dimensionalPairing;
    if (semanticRoll < 35) {
      const exactPool = shared.perceptualModifiers[`${traits.family}:${traits.mood}`];
      const perceptualPool = exactPool?.length ? exactPool : shared.perceptualModifiers[traits.family];
      if (perceptualPool?.length) {
        modifiers = perceptualPool;
        semanticPairing = perceptualPairing;
      }
    } else if (semanticRoll >= 80) {
      nouns = shared.associativeNouns;
      semanticPairing = associativePairing;
    }

    const prefersMatch = requestedPhoneticPreference !== "unrestricted";
    const match = prefersMatch ? pickPair(modifiers, nouns, requestedPhoneticPreference, `${seed}:match`) : null;
    const pair = match ?? pickPair(modifiers, nouns, "unrestricted", `${seed}:unrestricted`);
    if (!pair) throw new Error(`No distinct words available for ${bank.id} (${semanticPairing})`);

    return {
      ...pair,
      semanticPairing,
      requestedPhoneticPreference,
      phoneticOutcome: match ? "satisfied" : prefersMatch ? "fallback" : "unrestricted",
      name: `${displayWord(pair.modifier)} ${displayWord(pair.noun)}`,
    };
  };
}
