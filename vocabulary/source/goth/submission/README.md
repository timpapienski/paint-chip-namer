# Paint Fiction — Goth Vocabulary Acquisition

This archive is the source-backed vocabulary artifact for the **Goth** dimension of Paint Fiction. It contains 1,000 unique lexical entries intended for deterministic procedural color naming: **700 nouns/noun compounds** and **300 adjectives or grammatically suitable modifiers**.

No Paint Fiction application code is modified by this package.

## Measured result

- Total accepted lexical entries: **1,000**
- Nouns / noun compounds: **700**
- Modifiers: **300**
- Unique normalized surface forms: **1,000**
- Direct editorial seed acquisition: **828 (82.8%)**
- Curated lexical-graph discoveries: **172 (17.2%)**
- Exact CMUdict phonetic coverage: **665 / 1,000 (66.5%)**
  - nouns: **443 / 700 (63.29%)**
  - modifiers: **222 / 300 (74.0%)**
- Entries with multiple CMUdict pronunciations: **50**
- Multiword entries: **134**
- AI-generated accepted lexical entries: **0**

The 335 entries without exact CMUdict records are preserved. Their phonetic fields are null; no pronunciations were invented and no multiword pronunciations were assembled from component words.

## Package contents

- `goth_vocabulary.json` — canonical interchange artifact.
- `goth_vocabulary.csv` — flat CSV mirror of the canonical records.
- `editorial_sample_50.csv` — 50-entry editorial review sample.
- `counts.json` — measured counts, coverage, territory balance, source metadata and fingerprints.
- `editorial_search_seeds.json` — editorial search vocabulary used to acquire exact WordNet lemmas and seed graph exploration.
- `editorial_curation.json` — quotas, graph allowlist, sample specification and exclusions.
- `source_fingerprints.json` — compact source-version and checksum record.
- `SOURCE_CITATIONS.md` — source URLs, version notes, licensing summary and citations.
- `licenses/` — verbatim Open English WordNet, Princeton WordNet and CMUdict license notices from the source distributions used.
- `scripts/acquire_goth.py` — reproducible WordNet acquisition and graph-selection script.
- `scripts/enrich_phonetics.py` — reproducible sense-key and CMUdict enrichment/export script.
- `scripts/build_all.py` — convenience runner for both stages.
- `requirements.txt` — Python dependencies.
- `audit/selection_manifest.{json,csv}` and `audit/selection_stats.json` — the accepted pre-phonetic selection used for this build.

## Lexical source provenance

### Open English WordNet

Primary lexical source: **Open English WordNet 2025 Edition**.

- Release tag: `2025-edition`
- Source commit embedded in the supplied archive: `dc343f2683279ecbb13fab4e2fd778d7b162d287`
- Supplied source ZIP SHA-256: `09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd`
- Repository: https://github.com/globalwordnet/english-wordnet
- Website: https://en-word.net/
- License: Open English WordNet is derived from Princeton WordNet under the WordNet License and further developed under **CC BY 4.0**. Both source notices are included in `licenses/`.

Every accepted Goth word is present in the supplied Open English WordNet 2025 dataset. The AI-assisted editorial material in this archive consists of search seeds, territory assignments, graph curation and exclusions; it is **not** used to fabricate lexical entries.

### CMUdict

Secondary phonetic source: **Carnegie Mellon Pronouncing Dictionary**, using the raw data distributed with Python package `cmudict==1.1.3`.

- Package release: `1.1.3`
- Raw `cmudict.dict` SHA-256: `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`
- CMUdict data license SHA-256: `bd4ce8e44170a5f9f481310ca85c51de3c4f851a65e679b40e603b143bd3542a`
- Repository: https://github.com/cmusphinx/cmudict
- Package release: https://pypi.org/project/cmudict/1.1.3/

The CMUdict data license is included verbatim in `licenses/CMUDICT_LICENSE.txt`. The Python distribution used as a reproducible data wrapper reports GPL-3.0-or-later package metadata; that wrapper is a dependency and is not redistributed in this ZIP.

## Acquisition methodology

The final acquisition intentionally uses a narrower rule than the exploratory research pass.

1. Parse OEWN `noun.*.yaml` and `adj.*.yaml` source files and build an exact lemma-to-synset index.
2. Organize editorial search seeds across 21 semantic territories covering mourning, funerary practice, ecclesiastical architecture, ritual, folklore, medieval artifacts, anatomy, apothecary material, cemeteries, decaying estates, dark romantic literature, celestial/nocturnal phenomena, creatures, botanical decay, textiles, relics, grief, time, tenderness, materials/light/weather and spiritual uncertainty.
3. Accept direct candidates only when the editorial term is an **exact OEWN lemma**. The final accepted artifact does not use definition matching or model-generated synonyms.
4. Explore one WordNet graph hop from editorial seeds only when the seed resolves to a single exact sense. This anti-polysemy gate prevents ambiguous seeds from wandering into unrelated senses.
5. For nouns, graph exploration uses relevant hypernym/hyponym and meronym/holonym relationships. For modifiers, it uses `similar`, `also` and `attribute` relationships and their reverse edges where applicable.
6. Editorially review graph discoveries and retain only the allowlisted terms in `editorial_curation.json`. This is where useful surprises such as `clepsydra`, `sphagnum`, `calvaria`, `foundling`, `adder's tongue`, and `starlit` survive while accidental semantic drift is rejected.
7. Enforce balanced territory quotas, the 700/300 POS split, a 1,000-surface-form global de-duplication rule, and editorial exclusions.
8. Preserve OEWN definition, lexfile, synset ID and matching sense key(s) for every accepted entry.

The resulting **172 graph entries (17.2%)** are therefore genuinely reachable through the lexical graph, not words invented after the fact. The remaining **828 (82.8%)** are exact editorial-seed lemmas present in OEWN.

## Phonetic enrichment methodology

Phonetic enrichment is an exact lexical lookup against CMUdict.

For each accepted entry:

- `arpabet` is the first pronunciation returned by the exact CMUdict lexical record.
- `initialSound` is the first ARPABET phoneme with stress digits removed.
- `syllables` is the number of ARPABET vowel phonemes carrying a `0`, `1`, or `2` stress marker.
- `rhymeKey` starts at the **final stressed vowel** (`1` or `2`) and includes all subsequent phonemes, with stress digits removed.
- `alternativePronunciations` preserves every additional CMUdict pronunciation with the same derived metadata.
- If CMUdict has no exact record for the complete lexical entry, `available` is `false` and the derived fields are null.

No multiword synthesis is performed. A phrase such as `mourning ring` is not constructed from the CMUdict records for *mourning* and *ring*.

CMUdict pronunciation lists are lexical rather than WordNet-sense-tagged. For heterographs/homographs with multiple CMUdict pronunciations, the export preserves the CMUdict order and all alternatives rather than guessing which pronunciation belongs to a particular sense.

## Interchange compatibility

`goth_vocabulary.json` uses the Paint Fiction vocabulary family structure established for Grunge: a word/POS lexical record, nested WordNet provenance, a discovery record, and nested phonetic metadata containing `available`, `arpabet`, `initialSound`, `rhymeKey`, `syllables`, and `alternativePronunciations`. The CSV is a flattened mirror intended for inspection or tooling.

The canonical schema identifier is:

`paint-fiction-vocabulary-1.0`

## Reproducing the build

Use Python 3.9+ with the dependencies in `requirements.txt` and the Open English WordNet 2025 source tree.

```bash
python scripts/acquire_goth.py \
  --wordnet-root /path/to/english-wordnet-2025-edition/src/yaml \
  --seeds editorial_search_seeds.json \
  --curation editorial_curation.json \
  --out build

python scripts/enrich_phonetics.py \
  --selection build/selection_manifest.json \
  --wordnet-root /path/to/english-wordnet-2025-edition/src/yaml \
  --curation editorial_curation.json \
  --out build \
  --wordnet-archive /path/to/english-wordnet-2025-edition.zip
```

Or use the convenience runner:

```bash
python scripts/build_all.py \
  --wordnet-root /path/to/english-wordnet-2025-edition/src/yaml \
  --wordnet-archive /path/to/english-wordnet-2025-edition.zip \
  --out build
```

`--wordnet-archive` is optional for computation but recommended so the output records the exact source ZIP SHA-256.

## Editorial note

The acquisition deliberately avoids reducing Goth to a small cluster of darkness/Halloween stereotypes. The corpus includes death and ritual, but also tenderness, pale materials, domestic traces, celestial light, botanical forms, fabric, memory and ordinary objects altered by time. This breadth is intentional: Paint Fiction needs combinations that can be mournful, funny, gentle, unsettling, dignified, bright or absurd rather than merely “goth-looking.”
