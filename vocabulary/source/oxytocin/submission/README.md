# Paint Fiction — Oxytocin Vocabulary Acquisition

This bundle contains a source-backed 1,000-entry vocabulary for the **Oxytocin** creative dimension of Paint Fiction. “Oxytocin” is used here as a metaphor for affection, attachment, belonging, familiarity, trust, companionship, shared happiness, nostalgia, and the ordinary circumstances in which those experiences occur; it is not a scientific claim about hormonal response.

The acquisition philosophy favors evocative ordinary artifacts and experiences over abstract emotional labels: the linguistic ingredients should create opportunities for personal memory, semantic dissonance, humor, tenderness, and serendipity rather than prescribe what happiness looks like.

## Measured result

| Measure | Result |
| --- | ---: |
| Total lexical entries | 1,000 |
| Nouns / noun compounds | 700 |
| Modifiers | 300 |
| Direct editorial-seed matches | 771 (77.1%) |
| One-hop lexical-graph discoveries | 229 (22.9%) |
| Exact CMUdict pronunciation coverage | 642 (64.2%) |
| Entries deliberately retained without CMUdict pronunciation | 358 (35.8%) |
| Synthesized pronunciations | 0 |
| Multiword lexical entries | 247 (24.7%) |
| Entries with OEWN synset IDs | 1,000 (100%) |
| Entries with OEWN sense keys | 1,000 (100%) |
| AI-generated vocabulary additions | 0 |

Pool-specific CMUdict coverage is 58.14% for nouns and 78.33% for modifiers.

### Semantic balance

- affection_and_companionship: 167
- belonging_and_community: 167
- childhood_and_discovery: 167
- family_and_domestic_life: 167
- nostalgia_and_cultural_memory: 166
- sensory_experience: 166

These categories are acquisition/editorial controls, not rigid meanings assigned to the words. A selected term can support associations outside the category that led to its discovery.

## Sources and pins

### Open English WordNet

- Dataset: **Open English WordNet**
- Version/tag: **2025-edition**
- Release commit: `dc343f2683279ecbb13fab4e2fd778d7b162d287`
- Repository: <https://github.com/globalwordnet/english-wordnet>
- Release: <https://github.com/globalwordnet/english-wordnet/releases/tag/2025-edition>
- Supplied source archive SHA-256: `09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd`

Every emitted vocabulary entry is an actual OEWN lemma and retains its selected synset ID, definition, lexicographer file, and one or more OEWN sense keys. Editorial seeds guide discovery but are not themselves treated as vocabulary provenance.

### CMUdict

- Dataset: **Carnegie Mellon Pronouncing Dictionary**
- Repository: <https://github.com/cmusphinx/cmudict>
- Python data wrapper used for the pinned build: `cmudict==1.1.3`
- `cmudict.dict` SHA-256: `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`

CMUdict enrichment is exact-entry only. The acquisition script does not concatenate word pronunciations to manufacture pronunciations for phrases and does not infer missing records.

See `SOURCES.md`, `source_manifest.json`, and `licenses/` for source details, fingerprints, citation information, and license notices.

## Acquisition method

1. Parse the native OEWN 2025-edition YAML source into synsets, lemmas, lexical relations, definitions, POS data, and sense keys.
2. Use six balanced editorial territories and explicit concrete search seeds to retrieve candidate lemmas.
3. Resolve ambiguous seeds to context-appropriate WordNet senses, including explicit pins for ordinary senses where a seed has strong polysemy.
4. Expand eligible seeds by **one lexical-graph hop**. Useful graph relations include synset synonyms, context-safe noun relations, and adjective `similar` relations.
5. Apply editorial filters to remove obvious semantic drift, gratuitously distressing/offensive vocabulary, excessively generic abstractions, unwanted inflections, and graph artifacts.
6. Limit synonym clustering (maximum two selected entries from the same synset) and balance selection across the six semantic territories.
7. Select exactly 700 nouns/noun compounds and 300 modifiers.
8. Enrich exact CMUdict matches with ARPABET pronunciation, initial phonetic sound, rhyme key, syllable count, and alternative pronunciations where present.
9. Retain unmatched entries with explicit missing phonetics; do not synthesize pronunciation data.
10. Emit JSON/CSV interchange data, a 50-entry editorial review sample, measured counts, and acquisition diagnostics.

The graph-discovery proportion is computed from the final selected vocabulary, not from the larger candidate pool.

## Phonetic methodology

For each exact CMUdict pronunciation:

- `arpabet`: complete CMUdict phoneme sequence.
- `initial`: first phoneme with stress digits removed.
- `rhyme_key`: final primary/secondary stressed vowel and all subsequent phonemes; if a record contains no primary/secondary stress, the final vowel and subsequent phonemes are used.
- `syllable_count`: count of phonemes carrying a CMU stress digit.
- `alternatives`: additional exact CMUdict pronunciations, if present.

Entries without an exact CMUdict record have `available: false`, `primary: null`, and no fabricated alternatives.

## Interchange structure

`oxytocin_vocabulary.json` uses schema identifier:

`paint-fiction-vocabulary-interchange-1`

Top-level vocabulary pools are `nouns` and `modifiers`. Each entry carries:

- `term` and grammatical `pos`
- exact OEWN source metadata
- discovery metadata (`direct_seed` or `graph`, category, seed, relation)
- phonetic enrichment metadata

The flattened CSV carries the same acquisition/provenance concepts in tabular form.

## Files

- `oxytocin_vocabulary.json` — canonical interchange vocabulary.
- `oxytocin_vocabulary.csv` — flattened 1,000-entry export.
- `editorial_sample_50.csv` — balanced human-review sample.
- `counts.json` — measured totals, category balance, graph/direct proportions, and phonetic coverage.
- `acquisition_diagnostics.json` — candidate-pool and selection diagnostics.
- `editorial_search_seeds.json` — source-backed discovery controls and editorial configuration.
- `scripts/acquire_oxytocin.py` — reproducible OEWN acquisition + CMUdict enrichment build.
- `scripts/validate_bundle.py` — integrity checks for counts, OEWN provenance, sense keys, and phonetic policy.
- `requirements.txt` — pinned Python dependencies used by the scripts.
- `SOURCES.md` and `source_manifest.json` — provenance and fingerprints.
- `licenses/` — applicable source citation/license notices.
- `BUNDLE_SHA256SUMS.txt` — SHA-256 fingerprints of delivered bundle files (generated after validation).

## Reproduction

Install the pinned dependencies in a clean Python environment:

```bash
python -m pip install -r requirements.txt
```

Acquire from an extracted Open English WordNet 2025-edition directory:

```bash
mkdir -p rebuild
python scripts/acquire_oxytocin.py \
  --oewn-dir /path/to/english-wordnet-2025-edition \
  --seeds editorial_search_seeds.json \
  --out-dir rebuild
```

Validate a generated-data-only rebuild:

```bash
python scripts/validate_bundle.py --data-only rebuild
```

Validate this complete delivered bundle:

```bash
python scripts/validate_bundle.py .
```

A deterministic build should reproduce the generated JSON/CSV/counts/diagnostics byte for byte when run against the same pinned OEWN source archive, editorial seed file, script version, dependency pins, and CMUdict dictionary bytes.

## Licensing

Open English WordNet is derived from Princeton WordNet under the WordNet License and further developed under Creative Commons Attribution 4.0 International. Attribution is required to Princeton WordNet and the Open English WordNet team. The exact notices supplied with the dataset are included in `licenses/`.

CMUdict data is distributed under Carnegie Mellon University's permissive license; the exact data notice is included. The Python `cmudict` wrapper used to access the pinned dictionary data is GPL-3.0-or-later; its license notice is included separately. This bundle does not copy wrapper source code.

## Scope

This package is a vocabulary-acquisition artifact only. It does **not** modify or integrate with the Paint Fiction application and it does not contain generated finished paint names.
