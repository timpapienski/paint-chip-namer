# Accepted vocabulary staging

Goth, Oxytocin, and Shared Associative passed creative acceptance and are staged as immutable local banks. Two independent conversions produced byte-identical results. The [conversion proof](conversion-proof.json) records the runtime and notice hashes. The original submissions and [verified source notices](../source-notices/README.md) remain in the project.

| Bank | Staged vocabulary | Unique entries |
| --- | --- | ---: |
| Goth | [goth-1](../../../runtime/goth-1/goth.json) | 1,000 |
| Oxytocin | [oxytocin-1](../../../runtime/oxytocin-1/oxytocin.json) | 1,000 |
| Shared Associative | [shared-associative-1](../../../runtime/shared-associative-1/shared.json) | 1,000 |

For Oxytocin, the pinned WordNet archive has no noun entry for **flying disc** or **flying disk**. The selected equivalent is **discus**, in its thrown-disk sense `03211323-n`. **Vacuum flask** replaced **thermos** and is unique in Oxytocin. The bank retains 700 nouns and 300 adjectives.

Shared Associative includes the five approved sense or spelling changes and the previously approved **vacuum flask** correction. **Gramophone** and **yo-yo** remain in ordinary noun usage. Distinct synonymous entries remain eligible.

The owner granted final creative acceptance for [Shared Perceptual](../perceptual-targeted-review/README.md) and the combined shared bank. All five dimensions and the combined shared bank are staged in [v1.1-vocabulary-1](../../../runtime/v1.1-vocabulary-1). The earlier associative-only staging remains available for provenance.

Reproduce the frozen bundle from the repository root:

~~~text
node tools/acquisition/freeze-vocabulary.mjs
~~~

Pass an output directory followed by `--verify-classifier` to repeat the exhaustive RGB coverage check during conversion. See the [frozen conversion proof](frozen-bundle-proof.json) for byte hashes and counts. The prior individual-bank staging can be reproduced with:

~~~text
node tools/acquisition/stage-accepted-vocabulary.mjs vocabulary/review/v1.1-acquisition-review/accepted vocabulary/review/v1.1-acquisition-review/source-notices vocabulary/runtime
~~~
