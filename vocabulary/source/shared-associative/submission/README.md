# Paint Fiction - Shared Associative Vocabulary

## Status
Source-validated 1,000-entry acquisition; provisional for final editorial sense review, Grunge interchange reconciliation and runtime acceptance. No application files modified. This is not a runtime shared.json.

## Sources and licensing
- Open English WordNet 2025 Edition: https://en-word.net/ and https://github.com/globalwordnet/english-wordnet, archive comment commit dc343f2683279ecbb13fab4e2fd778d7b162d287. SHA-256 of supplied ZIP: 09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd. Original license reproduced in WORDNET_LICENSE.md; source definitions and lexical identifiers retained with attribution.
- CMUdict Python distribution 1.1.3, upstream https://github.com/cmusphinx/cmudict. SHA-256 of actual installed dictionary bytes: 81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22. License reproduced in CMUDICT_LICENSE.txt. Package version and bytes verified in this environment; prior Grunge fingerprint not available for comparison.

## Methodology
Independent editorial search seeds were developed across the fifteen requested territories, not copied from dimensional banks. The script indexes noun lexical entries and noun synsets from the supplied archive's YAML. Seed senses are initially chosen by territory-specific lexical-file preference and then source order; this is a heuristic rather than exhaustive contextual sense adjudication. The graph includes actual noun-synset relations and explicitly marked inverse edges. The script walks one-hop neighbors and constrained two-hop neighborhoods, including hypernym/hyponym and part/whole links where present. It records paths using source synset IDs and relation labels, and excludes every normalized seed from the graph-discovery pool. Graph selection is explicitly curated in graph_selection.txt. Remaining entries are selected by round-robin traversal of ordered editorial seed lists, rejecting normalized duplicates, redundant selected synsets, generic graph anchors and selected spelling variants. The territory balancing is an editorial heuristic, not a hard quota. No selection is driven by pronunciation availability. Counts of traversals include repeated path visits, and graph candidate totals can overlap between territories. Graph paths establish the recorded relationship, not necessarily the best editorial sense for every homograph.

The output has 1,000 unique noun records, 639 direct seed matches and 361 graph discoveries. All records pass source membership checks for lemma, sense key and synset ID. All selected graph paths pass adjacency validation. The two graph-selection candidates absent from their verified territory pool were rejected rather than credited as discoveries. The exclusion log records attempted additions rejected by explicit rules; remaining seed candidates not reached after filling the bank are not counted as exclusions or replacements. Missing direct seed matches are separately listed. The review sample is purposive, not random.

## Phonetics
Exact normalized whole-entry lookup in CMUdict, preserving all returned alternative pronunciations. No compound pronunciation synthesis. ARPABET tokens are retained; initial key strips stress digits from first phoneme; rhyme key begins at the final vowel carrying primary or secondary stress (fallback: final vowel), with stress digits stripped; syllable count is number of vowel tokens with stress digits. Missing pronunciations use empty arrays. 896 entries matched and 92 had alternatives. Confirm the stress/rhyme key conventions and array names against local Grunge conversion before import.

## Reproduce
Python 3.13 was used with PyYAML and cmudict==1.1.3. Install dependencies in an isolated environment: `python -m pip install -r requirements.txt`. From this directory run `python acquire.py /path/to/english-wordnet-2025-edition.zip`. Use `--review` to regenerate the ranked graph research shortlist and matched seed list. The script asserts exact record count, normalization uniqueness, source membership and graph-path validity. Source files are not bundled; use the original supplied archive. Outputs are deterministic with identical inputs and dependencies.

## Outstanding validation before production import
1. Compare fields, JSON shape, CSV encoding conventions and phonetic keys with Grunge interchange and local CMUdict fingerprints; convert only through the existing Codex pipeline.
2. Conduct final contextual sense audit, especially polysemous words (e.g. slide, ring, bit, die, plane, Host, Twin, Loafer), and confirm source capitalization is appropriate. A valid sense key is not proof of the intended sense. Replace or correct senses using the actual source index; maintain verified graph paths if retaining graph-discovery designation.
3. Final editorial check for close synonyms, generic anchors missed by the exclusion list, trademark-derived lexemes (e.g. Dictaphone, thermos), inflections, and broad temporal/cultural balance. The current seed list and manual graph selection establish creative direction, but the final 1,000 were not individually hand-adjudicated. Some broadly useful nouns remain. In particular, the prompt examples lunchbox and galoshes are absent from the final list; see unmatched seed and exclusion logs, and consider verified spelling alternatives in local review. Do not presume examples are mandatory.
4. Review nature coverage and other territories for narrower clustering; the selected list uses balanced territory counts, not necessarily balanced subterritories. Replace overly redundant terms with graph-verified discoveries where appropriate.
5. Verify runtime conversion produces only associativeNouns, with optional phonetic keys; do not change the application or naming algorithm. Re-run tests and recalculate measured counts after edits. No claims of byte-for-byte Grunge compatibility or production acceptance are made.

## Contents
- associative_vocabulary.json / .csv: full development records, including source definitions and graph paths.
- editorial_sample_50.csv: purposive editorial review.
- counts.json: measured counts and fingerprints.
- seeds.txt, graph_selection.txt, graph_candidates.txt, matched_seeds.txt: editorial search and selection research.
- editorial_exclusions.csv, unmatched_seeds.csv: audit artifacts.
- acquire.py, requirements.txt: reproducible acquisition and enrichment.
- original_acquisition_prompt.md: original user brief.
- WORDNET_LICENSE.md, CMUDICT_LICENSE.txt: source license notices.
