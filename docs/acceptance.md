# Acceptance methodology and results

## Traditional naming parity

The `v1.0.0` tag provides the reference browser script. The verifier runs that script with its original inline vocabulary and then runs the same naming code with the parsed Traditional JSON tables. It compares the exact generated name for every six-digit RGB color from `#000000` to `#FFFFFF`.

| Measurement | Result |
| --- | ---: |
| RGB inputs compared | 16,777,216 |
| Naming mismatches | 0 |
| Exact color anchors preserved | 5 |
| Neutral name entries preserved in order | 30 |
| Chromatic name entries preserved in order | 300 |

The exhaustive comparison passed during Traditional extraction in commit `5ae2912`. The verifier also checks the anchor names, lowercase and whitespace normalization for anchor inputs, and rejection of malformed hex values. The runtime browser files at the baseline tag retain their original bytes.

Run the exhaustive verification from the repository root with Node.js:

```text
node tools/extract-traditional.mjs --all-colors
```

The regular development test suite checks a 4,096-color grid and the anchors and verifies the exact contents of the extracted JSON. Run it with:

```text
node --test tools/development.test.mjs
```

## Shared Perceptual classifier coverage

The owner accepted the exhaustive coverage check for the baseline classifier. The development verifier ran **all 16,777,216 RGB inputs** through the tagged application classifier and compared its output to the Shared Perceptual bucket index.

| Measurement | Result |
| --- | ---: |
| Reachable exact buckets covered | 65 of 65 |
| Chromatic family and mood buckets | 60 |
| Neutral lightness buckets | 5 |
| Vocabulary entries per exact bucket | 8 to 130 |
| Chromatic family fallbacks | 10, each with the same 116 modifiers |
| Total bucket assignments | 3,549 across 500 entries |

The [classifier evidence](../vocabulary/review/v1.1-acquisition-review/classifier-buckets.json) records a witness color and exact RGB population for every reachable bucket. The [technical review](../vocabulary/review/v1.1-acquisition-review/README.md) gives the reproduction commands.

The [targeted Shared Perceptual editorial review](../vocabulary/review/v1.1-acquisition-review/perceptual-targeted-review/README.md) preserves the measured 65-bucket coverage and the minimum of eight entries per exact bucket. The owner granted final creative acceptance to the revised assignments and the combined shared bank. The accepted revision contains 3,317 assignments across 500 entries, 65 exact buckets with 8 to 132 entries each, and all 10 unchanged family fallbacks.

## Experimental generator acceptance

Development-harness acceptance passed with fixtures for unrestricted, satisfied, and fallback outcomes and for rejecting identical lexical pairs. During v1.1 acceptance, repeat these checks using traces from the actual generator for Grunge, Goth, Oxytocin, and Steam Punk.

- Verify that each diagnostic records the input color and dimension, selected pairing, requested phonetic preference, realized outcome, generated name, and vocabulary bundle version.
- Verify a satisfied phonetic preference and an unrestricted fallback. Record requested preferences separately from realized matches.
- Verify that identical modifier and noun entries are excluded when selecting an unrestricted pair, a phonetic match, or a fallback pair.

The frozen banks passed preflight. Actual-generator acceptance is pending v1.1 implementation.
