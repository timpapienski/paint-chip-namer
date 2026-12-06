# Vocabulary technical review

The four submissions and their prompts are preserved separately from the historical technical audit, accepted runtime staging, and the current Perceptual proposal. The [editorial samples](../../../docs/vocabulary-editorial-samples.md) show the words for final creative review. The original submissions remain alongside the corrected interchange.

| Bank | Submitted entries | Unique spellings | Exact CMUdict matches | Verified graph discoveries | Conversion status |
|---|---:|---:|---:|---:|---|
| Goth | 1,000 | 1,000 | 665 | 172 | Passes the existing converter. |
| Oxytocin | 1,000 | 998 | 642 | 229 | Submitted bank fails the uniqueness check. The conditional revision passes. |
| Shared Perceptual | 500 | 500 | 332 | 38 | Passes projection after canonical key ordering and license reconciliation. |
| Shared Associative | 1,000 | 1,000 | 896 | 361 | Passes projection as submitted and with the owner's approved lexical edit. |

Every submitted lexical entry was traced to a pinned OEWN record. The four Oxytocin sense-key differences were reconciled against the exact source spelling and original synset. The pinned CMUdict ARPABET strings, alternate pronunciations, and availability counts match all four submissions. The local lexical index was reused. The package manifests for Goth, Oxytocin, and Shared Perceptual matched every listed file. Shared Associative supplied source fingerprints and the received ZIP hash is recorded.

## Oxytocin

- The submitted surface forms **ceramic** and **hand-me-down** each occur in the noun and adjective lists. The conditional preview keeps the noun copies and uses the source-verified adjectives **earthen** and **bygone** in the same respective territories. It preserves 700 nouns and 300 adjectives.
- The submitted keys for **apothecary's shop** and **ironmonger's shop** dropped apostrophes. **hide and go seek** and **bow tie** included sense keys belonging to hyphenated aliases. The reconciliation keeps the original visible labels and exact sense keys for those spellings.
- Oxytocin stored stress digits in rhyme keys for the 642 entries with phonetics. The preview derives stress-free keys from the pinned ARPABET records. The phonemes and pronunciation variants are unchanged. **high-five** is a verified WordNet spelling. Its seed is written **high five**.
- The Oxytocin submission also contains the brand-derived surfaces **Frisbee** and **thermos**. The conditional preview retains them for owner review.

## Shared Perceptual

The tagged application classifier was evaluated across all 16,777,216 RGB colors. There are **65 reachable exact buckets**, all covered, with 8 to 130 entries per bucket. The 10 valid chromatic family fallback keys each contain the same 116 general-purpose modifiers. The submitted index accounts for 3,549 assignments across the 500 entries. The five neutral buckets use exact keys and have no separate neutral fallback.

The supplied key arrays for **brooch** and **misshapen** contain the correct values in a different order. The preview restores the established pinned-source order. The package inherits its lexical records from the Grunge reservoir. This review checked them directly against the pinned archive. The package's OEWN notice is a summary and its supplied Princeton text differs from the pinned archive. Use the [pinned OEWN and Princeton notices](../../source/steam-punk/README.md) that were verified during Steam Punk validation.

## Shared Associative

The bundle identifies itself as provisional for contextual sense review and interchange acceptance. Its 1,000 distinct nouns cover all 15 declared territories with 59 to 75 entries per territory. There are 487 terms with multiple possible WordNet noun senses, including 30 with eight or more. The chosen senses contain zero repeated synsets. Looking across unselected senses yields 55 overlap groups, including **parlor / sitting room** and **passage / passageway**. These are review leads. Top-level generic words **thing**, **object**, and **information** are absent. Ordinary objects and social circumstances remain represented.

The [proposed editorial changes](editorial-proposals.json) address specific sense drift and a brand-derived term. They replace **column** with **colonnade**, **bill** with **corkage**, and **thermos** with **vacuum flask**. They select better-attested contextual senses for **form**, **bowl**, and **host**. The proposal preserves the noun count and territory counts and introduces zero repeated selected synsets. The original sample remains archived with the submission. **Gramophone** and **yo-yo** were flagged for historical-name review, and **squeegee** resolves to a generic tool sense in the source. [Thermos brand history](https://thermos.com/pages/history) · [Library of Congress on the gramophone](https://www.loc.gov/collections/emile-berliner/articles-and-essays/gramophone/)

The [reconciled associative interchange](associative-normalized.json) uses the established Grunge fields and stress-free phonetic keys. Its submitted and conditional projections both produce 1,000 entries in `shared.json` under `associativeNouns`. Preserve the original attribution and supply the [pinned Princeton notice](../../source/steam-punk/wordnet_WNDB_License.txt), which was absent as a separate file in the submission.

## Reproduce the dry runs

From the repository root, use the existing WordNet cache, inputs in Downloads, and pinned CMUdict data directory:

~~~text
python tools/acquisition/audit_vocabulary_bundles.py <downloads> <wordnet-cache> <cmudict-data-dir> <audit-output>
python tools/acquisition/propose_vocabulary_review.py <downloads> <wordnet-cache> <cmudict-data-dir> <audit-output>
node tools/acquisition/review-vocabulary.mjs <audit-output> <preview-output>
~~~

The existing converter was used without a schema change. Each projection was reproduced byte for byte. The [conversion proof](conversion-proof.json) records SHA-256 values for the drafts. The [classifier evidence](classifier-buckets.json) includes one RGB witness and the measured population for every exact bucket.

## Approved revisions and remaining editorial review

The [owner-approved changes](editorial-decisions-approved.json) retain **earthen** and **bygone** as Oxytocin adjectives, reconcile the original sense keys and stress-free rhyme keys, restore source ordering for **brooch** and **misshapen**, and substitute **vacuum flask** for **thermos** in Shared Associative. The Oxytocin and Associative revised interchange files remain in this review directory. All other associative entries, including distinct synonymous expressions, are retained. The [approved-edit conversion proof](approved-edits-proof.json) records the preview hashes from the earlier editorial review.

The [source notices](source-notices/README.md) reconcile the original package notices against the pinned WordNet and CMUdict data. The accepted exhaustive classifier measurements are also recorded in the [project acceptance documentation](../../../docs/acceptance.md).

Goth, Oxytocin, and Shared Associative are creatively accepted and [staged locally](accepted/README.md). The owner granted final creative acceptance to the [Shared Perceptual reassignment](perceptual-targeted-review/README.md) and the combined shared bank. See the [frozen bundle](../../runtime/v1.1-vocabulary-1) and [final acceptance record](accepted/final-creative-acceptance.json).
