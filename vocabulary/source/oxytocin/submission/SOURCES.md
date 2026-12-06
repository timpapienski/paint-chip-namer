# Source Provenance and Citations

## 1. Open English WordNet

**Role:** authoritative lexical source for every selected vocabulary entry.

- Project: Open English WordNet
- Pinned release/tag: `2025-edition`
- Release commit: `dc343f2683279ecbb13fab4e2fd778d7b162d287`
- Repository: <https://github.com/globalwordnet/english-wordnet>
- Release page: <https://github.com/globalwordnet/english-wordnet/releases/tag/2025-edition>
- Supplied archive SHA-256: `09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd`

The build parses the actual native YAML files from the supplied archive. Every selected entry stores its OEWN synset ID and sense key(s); no vocabulary term is attributed to OEWN solely because it resembles a seed.

### License

The supplied OEWN license states that the resource is derived from Princeton WordNet under the WordNet License and is further developed under the Creative Commons Attribution 4.0 International License. It requires attribution to both Princeton WordNet and the Open English WordNet team.

Bundled notices:

- `licenses/OEWN_LICENSE.md`
- `licenses/PRINCETON_WORDNET_LICENSE.txt`
- `licenses/OEWN_citation.bib`

### Citation supplied with OEWN

McCrae, John P.; Rademaker, Alexandre; Bond, Francis; Rudnicka, Ewa; Fellbaum, Christiane. “English WordNet 2019 — An Open-Source WordNet for English.” Proceedings of the 10th Global Wordnet Conference, 2019, pp. 245–252. <https://aclanthology.org/2019.gwc-1.31>

The machine-readable BibTeX supplied by the dataset is retained in `licenses/OEWN_citation.bib`.

## 2. Carnegie Mellon Pronouncing Dictionary (CMUdict)

**Role:** phonetic enrichment only. CMUdict does not determine lexical inclusion.

- Dataset: Carnegie Mellon Pronouncing Dictionary
- Repository: <https://github.com/cmusphinx/cmudict>
- Python package used to access the data: `cmudict==1.1.3`
- Pinned dictionary data SHA-256: `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`

Only exact CMUdict entries are enriched. Missing entries remain missing. No ARPABET sequence, syllable count, initial sound, or rhyme key is fabricated from model knowledge.

### License

The exact Carnegie Mellon data license used by the installed dictionary is included as:

- `licenses/CMUDICT_DATA_LICENSE.txt`

The Python `cmudict` wrapper is a separate software package licensed GPL-3.0-or-later. Its license notice is included as:

- `licenses/CMUDICT_WRAPPER_GPL-3.0.txt`

The acquisition deliverable does not redistribute the wrapper's source code; `requirements.txt` records the pinned dependency used for reproducibility.

## 3. Editorial material

`editorial_search_seeds.json` is a project-authored acquisition control. Seeds direct exploration into childhood, domestic life, community, companionship, nostalgia/cultural memory, and sensory experience. They do not create lexical provenance. The final vocabulary contains **zero AI-generated vocabulary additions**; each emitted term is independently verified as an OEWN lemma.

## 4. Fingerprints

Machine-readable source fingerprints are recorded in `source_manifest.json`. Delivered artifact fingerprints are recorded in `BUNDLE_SHA256SUMS.txt`.
