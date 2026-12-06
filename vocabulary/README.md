# Vocabulary development

`source/grunge/` preserves the supplied Grunge interchange JSON, CSV, review sample, counts, licenses, citation, and acquisition materials. The supplied Python scripts and seed list are acquisition provenance. They were preserved as supplied and were not executed; their original paths and dependencies are documented in the package. The actual acquisition prompts were outside the archive. WordNet record references and pinned source fingerprints come from the supplied provenance.

From the repository root, run:

```text
node tools/convert-vocabulary.mjs grunge vocabulary/source/grunge vocabulary/runtime/grunge-review-1
node --test tools/development.test.mjs
node tools/trace-name.mjs "#808080" traditional
```

The converter verifies the supplied record counts, grammatical classes, provenance fields, and every pronunciation's initial, rhyme, and syllable keys. It retains source spelling and order. All supplied nouns remain available as head nouns and as noun-adjunct candidates for creative acceptance testing. List any specific adjunct exclusions by source spelling in `conversion.json`. Such exclusions only affect the modifier pool. The 300 supplied adjectives remain modifiers. Missing pronunciations are represented by omitted optional key arrays. Distinct keys from alternate pronunciations are retained in source order.

The generated `grunge-review-1` directory is an immutable single-dimension review bundle. Use a new version directory for any changed output. The release vocabulary bundle will need Traditional, the other three experimental dimensions, and the shared perceptual and associative pools. Include the applicable notices with the release vocabulary files. This review bundle is for development.

## Name diagnostics

The CLI runs outside the browser. It can trace the tagged Traditional behavior now. A future generator adapter can be passed as the third argument and must export `generateTrace({ color, dimension })`. It returns `semanticPairing`, `requestedPhoneticPreference`, `phoneticOutcome`, `name`, and `vocabularyBundleVersion` from the same selection call. The harness adds the input color and dimension to the output. Fixtures verify the response contract for satisfied, fallback, and unrestricted outcomes while the experimental generator is pending.

Pairing values are `perceptual+dimensional`, `dimensional+dimensional`, and `dimensional+associative`. The requested preference is `unrestricted`, `alliteration`, or `exact-rhyme`. Constrained outcomes are `satisfied` or `fallback`. An unrestricted request reports `unrestricted`. The Traditional trace reports pairing `traditional`, a null phonetic request, and outcome `not-applicable`.

## v1.1 release scope

The release order is Traditional, Grunge, Goth, Oxytocin, and Steam Punk. Creative acceptance starts with pairing weights of 35% perceptual plus dimensional, 45% fully dimensional, and 20% dimensional plus associative. The requested phonetic preference starts at 65% unrestricted, 25% alliteration, and 10% exact rhyme. Acceptance records should distinguish requested preferences from matches and fallbacks.
