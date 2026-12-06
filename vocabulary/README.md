# Vocabulary development

`source/grunge/` preserves the supplied Grunge interchange JSON, CSV, review sample, counts, licenses, citation, and acquisition materials. The supplied Python scripts and seed list are acquisition provenance. They were preserved as supplied and were not executed; their original paths and dependencies are documented in the package. The actual acquisition prompts were outside the archive. WordNet record references and pinned source fingerprints come from the supplied provenance.

From the repository root, run:

```text
node tools/convert-vocabulary.mjs grunge vocabulary/source/grunge vocabulary/runtime/grunge-review-1
node tools/extract-traditional.mjs --all-colors
node --test tools/development.test.mjs
node tools/trace-name.mjs "#808080" traditional
```

The converter verifies the supplied record counts, grammatical classes, provenance fields, and every pronunciation's initial, rhyme, and syllable keys. It retains source spelling and order. All supplied nouns remain available as head nouns and as noun-adjunct candidates for creative acceptance testing. List any specific adjunct exclusions by source spelling in `conversion.json`. Such exclusions only affect the modifier pool. The 300 supplied adjectives remain modifiers. Missing pronunciations are represented by omitted optional key arrays. Distinct keys from alternate pronunciations are retained in source order.

The immutable `traditional-v1.0.0/traditional.json` contains the three tables from the tagged baseline. The extraction keeps each list in source order. The parity check compares the original script with the same naming algorithm supplied with parsed JSON, including every RGB color when run with `--all-colors`. The quick test checks a 4,096-color grid and the five anchors.

The generated `grunge-review-1` directory is an immutable single-dimension review bundle. Use a new version directory for any changed output. Traditional, Grunge, Steam Punk, Goth, Oxytocin, and Shared Associative have validated local banks. The combined shared release bank awaits creative acceptance of the revised Shared Perceptual assignments. Include the applicable notices with the release vocabulary files. This review bundle is for development.

## Name diagnostics

The CLI runs outside the browser. It can trace the tagged Traditional behavior now. A future generator adapter can be passed as the third argument and must export `generateTrace({ color, dimension })`. It returns `semanticPairing`, `requestedPhoneticPreference`, `phoneticOutcome`, `name`, and `vocabularyBundleVersion` from the same selection call. Experimental adapters also supply the selected `modifier` and `noun` for validation. The harness adds the input color and dimension to the output. Fixtures verify the response contract for satisfied, fallback, and unrestricted outcomes while the experimental generator is pending.

Pairing values are `perceptual+dimensional`, `dimensional+dimensional`, and `dimensional+associative`. The requested preference is `unrestricted`, `alliteration`, or `exact-rhyme`. Constrained outcomes are `satisfied` or `fallback`. An unrestricted request reports `unrestricted`. The Traditional trace reports pairing `traditional`, a null phonetic request, and outcome `not-applicable`.

Experimental candidate pairs must use distinct entries. Compare the full lexical text after Unicode NFC normalization, lowercasing, and whitespace normalization. Apply the check before choosing a phonetic match and again in the unrestricted candidate pool. A same-word pair cannot satisfy a preference or serve as a fallback.

## v1.1 release scope

The release order is Traditional, Grunge, Goth, Oxytocin, and Steam Punk. Creative acceptance starts with pairing weights of 35% perceptual plus dimensional, 45% fully dimensional, and 20% dimensional plus associative. The requested phonetic preference starts at 65% unrestricted, 25% alliteration, and 10% exact rhyme. Acceptance records should distinguish requested preferences from matches and fallbacks.

## Steam Punk acquisition

Steam Punk is source-validated, editorially accepted, and staged locally as the immutable [steam-punk-1 runtime bank](runtime/steam-punk-1/steam-punk.json). See the [acceptance and reproducibility records](source/steam-punk/README.md) and [reusable local acquisition tools](../tools/acquisition/README.md).

## Acquisition acceptance and staging

See the [accepted local banks](review/v1.1-acquisition-review/accepted/README.md) for Goth, Oxytocin, and Shared Associative and the [targeted reassignment review](review/v1.1-acquisition-review/perceptual-targeted-review/README.md) for Shared Perceptual. The [earlier editorial samples](../docs/vocabulary-editorial-samples.md) and original submissions remain available.
