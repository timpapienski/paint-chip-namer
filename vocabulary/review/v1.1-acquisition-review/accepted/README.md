# Accepted vocabulary staging

Goth, Oxytocin, and Shared Associative passed creative acceptance and are staged as immutable local banks. Two independent conversions produced byte-identical results. The [conversion proof](conversion-proof.json) records the runtime and notice hashes. The original submissions and [verified source notices](../source-notices/README.md) remain in the project.

| Bank | Staged vocabulary | Unique entries |
| --- | --- | ---: |
| Goth | [goth-1](../../../runtime/goth-1/goth.json) | 1,000 |
| Oxytocin | [oxytocin-1](../../../runtime/oxytocin-1/oxytocin.json) | 1,000 |
| Shared Associative | [shared-associative-1](../../../runtime/shared-associative-1/shared.json) | 1,000 |

For Oxytocin, the pinned WordNet archive has no noun entry for **flying disc** or **flying disk**. The selected equivalent is **discus**, in its thrown-disk sense `03211323-n`. **Vacuum flask** replaced **thermos** and is unique in Oxytocin. The bank retains 700 nouns and 300 adjectives.

Shared Associative includes the five approved sense or spelling changes and the previously approved **vacuum flask** correction. **Gramophone** and **yo-yo** remain in ordinary noun usage. Distinct synonymous entries remain eligible.

The local shared artifact contains the accepted associative pool under `associativeNouns`. The [Shared Perceptual review](../perceptual-targeted-review/README.md) is pending creative acceptance before assembling the combined shared bank.

Reproduce the staged files with:

~~~text
node tools/acquisition/stage-accepted-vocabulary.mjs vocabulary/review/v1.1-acquisition-review/accepted vocabulary/review/v1.1-acquisition-review/source-notices vocabulary/runtime
~~~
