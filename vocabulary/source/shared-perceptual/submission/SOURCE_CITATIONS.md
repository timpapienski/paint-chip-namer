# Source citations and provenance

## Open English WordNet

- Dataset: Open English WordNet 2025 Edition (`2025-edition`)
- Release date: 31 December 2025
- Release commit: `dc343f2683279ecbb13fab4e2fd778d7b162d287` (short form `dc343f2`)
- Project: https://en-word.net/
- Repository: https://github.com/globalwordnet/english-wordnet
- Release: https://github.com/globalwordnet/english-wordnet/releases/tag/2025-edition
- Source tag: https://github.com/globalwordnet/english-wordnet/tree/2025-edition
- Expected supplied source-archive SHA-256 from the established Paint Fiction direct-source parse: `09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd`
- Supplied Project archive size: 9,392,084 bytes
- License: CC BY 4.0 for Open English WordNet, with Princeton WordNet attribution/license retained for underlying material.

The current execution environment could inspect the supplied archive metadata but could not materialize its raw bytes. The 500 lexical records in this package therefore retain the exact spellings, sense keys, synset IDs and graph-discovery provenance from the project's previously direct-source-validated OEWN 2025 interchange. No source identifiers were generated. `scripts/validate_oewn_archive.py` is supplied for a fresh archive-level check.

## CMUdict

- Repository: https://github.com/cmusphinx/cmudict
- Python distribution used: `cmudict` 1.1.3
- Data SHA-256: `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`
- Method: exact case-folded full-headword lookup; all returned pronunciations retained; no compound assembly or guessed pronunciation.
- Initial sound: first ARPABET phoneme with stress digits removed.
- Rhyme key: final primary/secondary stressed vowel and all following phonemes, stress digits removed.
- Syllable count: count of stress-marked vowel phonemes.

## Paint Fiction classifier source

The exact neutral identifiers and classifier boundaries were recovered from the supplied/current Paint Fiction `script.js` source. The five neutral identifiers are `white`, `pale`, `mid`, `deep`, `black`. This package does not modify the application.
