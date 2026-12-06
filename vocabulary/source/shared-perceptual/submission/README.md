# Paint Fiction — Shared Perceptual Vocabulary Acquisition

## Result

This package contains **500 unique, pre-nominal lexical entries** for the shared perceptual vocabulary used by Grunge, Goth, Oxytocin and Steam Punk. Traditional remains independent. No finished paint names were generated and the Paint Fiction application was not modified.

- Adjectives / adjectival modifiers: **172**
- Established noun adjuncts: **328**
- Exact CMUdict headword coverage: **332/500 (66.4%)**
- Graph-discovered entries retained from the source acquisition: **38**
- Direct editorial-seed matches: **462**
- Total perceptual bucket assignments: **3549**
- Minimum coverage of any of the 60 `family:mood` buckets: **8**
- Underrepresented `family:mood` buckets (<8): **0**

## Source validation status

Every retained spelling, WordNet sense key and synset identifier comes unchanged from the project's established **Open English WordNet 2025** acquisition interchange. That interchange documents a direct parse of the supplied OEWN source archive. The supplied 9.39 MB archive is present in this Project, but this execution environment did not authorize raw-byte materialization of the ZIP into the code container, so a second full archive parse could not be executed in this run.

No identifiers or pronunciations were invented to work around that limitation. The current run recomputed all CMUdict metadata from `cmudict` 1.1.3 and obtained an exact match to the retained phonetic records. Representative OEWN records and the 2025 release metadata were also independently checked against the official source. `scripts/validate_oewn_archive.py` performs the fresh all-entry archive validation when the ZIP is locally accessible.

Expected SHA-256 for the supplied OEWN source archive, recorded by the prior direct parse: `09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd`.

## Perceptual classifier compatibility

The classifier identifiers and boundaries were taken from the existing Paint Fiction application source rather than invented here. Chromatic families are `red`, `coral`, `orange`, `yellow`, `lime`, `green`, `teal`, `blue`, `violet`, `magenta`; moods are `pale`, `muted`, `classic`, `bright`, `deep`, `dark`. Neutral runtime identifiers are **`white`, `pale`, `mid`, `deep`, `black`**.

Neutral lightness boundaries:

- `white`: L > 0.93
- `pale`: 0.72 < L <= 0.93
- `mid`: 0.38 < L <= 0.72
- `deep`: 0.12 < L <= 0.38
- `black`: L <= 0.12

The existing neutral decision threshold is saturation < 0.18 when L < 0.18 or L > 0.90, otherwise saturation < 0.12.

## Editorial method

1. Begin with the source-validated OEWN 2025 interchange rather than free-generation.
2. Curate material, surface, transformation, environmental and sensory vocabulary that can function naturally before a dimensional noun.
3. Preserve source facts (POS, sense keys, synset IDs and graph path) separately from editorial perceptual judgments.
4. Assign words to multiple perceptual buckets where credible. Use family-level fallbacks when a hue association is meaningful but mood precision would be artificial.
5. Require coverage of all 60 chromatic `family:mood` cells and all five exact neutral identifiers; do not manufacture associations to satisfy a target.
6. Recompute phonetics using exact CMUdict headword lookup only. Missing pronunciations are retained as missing.
7. Deduplicate case-insensitively and assert exactly 500 unique entries.

Broad hue-neutral textures and textiles intentionally create substantial family-level fallback coverage. This is a feature of the shared perceptual bank: they ground a name in material or condition without forcing a complete color interpretation.

## Files

- `perceptual_vocabulary.json` — complete development interchange plus runtime-like bucket index.
- `perceptual_vocabulary.csv` — flat editorial review representation.
- `editorial_sample_50.csv` — deterministic spectrum/neutral review sample.
- `perceptual_coverage.csv` — all 75 runtime lookup buckets (60 family:mood + 10 family fallbacks + 5 neutrals).
- `counts.json` — measured counts, fingerprints, graph statistics, coverage and concerns.
- `editorial_search_seeds.txt` — editorial search proposals; not source evidence.
- `SOURCE_CITATIONS.md` — provenance and source URLs.
- `licenses/` — applicable notices.
- `validation/source_records_500.json` — retained source records used for this build.
- `validation/perceptual_assignments_500.json` — explicit editorial classification decisions.
- `scripts/` — reproducible validation, graph-exploration, enrichment and verification scripts.

## Runtime conversion

`perceptual_vocabulary.json` includes `bucket_index`, whose values contain `{text, initial?, rhyme?}` records organized by the exact lookup identifiers. It is intentionally a development interchange, not a direct edit to `shared.json`. Codex can convert this section into the application’s `perceptualModifiers` structure without changing the classifier or application behavior.

## Outstanding concerns

- Some built-environment and manufactured-object associations are characteristic rather than intrinsic; they are marked as editorial judgments.
- Broad family fallbacks should remain fallbacks rather than being expanded to invented `family:mood` precision.
- A fresh direct parse of the supplied OEWN archive remains the one reproducibility step that could not be executed in this environment; the included validator is designed specifically to close that loop.

The prompts cultivate possibility. The algorithm orchestrates serendipity. The human discovers meaning.
