# Acceptance methodology and results

## v1.1 engineering sprint closeout

Engineering acceptance was granted on December 6, 2026. The timed sprint closed at **11 minutes 58 seconds** against its original **60-minute** budget, with **48 minutes 2 seconds** unused.

| Record | Accepted result |
| --- | --- |
| Starting commit | `3472851cee6d66941069527d8bbb4d20224a7234` |
| Engineering acceptance checkpoint | Local tag `v1.1-engineering-accepted` at `48c6616d3cbc709c5d15f9ae166b4da563cc864a` |
| Vocabulary bundle | `v1.1-vocabulary-1`, all seven files matched their frozen SHA-256 hashes |
| Development suite | 10 passed, 0 failed in 60.45 seconds with exhaustive parity enabled |
| Traditional parity | 16,777,216 RGB inputs, 0 mismatches in 58.42 seconds |
| Experimental naming | 16,400 cases across four dimensions, 5,601 satisfied phonetic requests, and 4 verified fallbacks |
| Chrome 158 browser acceptance | 1 passed, 0 failed in 6.01 seconds across 1280 × 800 desktop and 390 × 844 and 320 × 568 emulated mobile viewports |
| Outstanding defects or specification deviations | None reported |
| Human experiential acceptance | Granted after desktop and physical mobile review |
| Final visual acceptance | Granted after review of the post-sprint corrections on staging |
| Production release authorization | Granted |

For `#808080`, the accepted run reported **Pencil Smudge** (Traditional), **Muffled Jury** (Grunge), **Uncanny Cadaver** (Goth), **Typewriter Tomato** (Oxytocin), and **Alloy Apprenticeship** (Steam Punk). Grunge `#CBF9BA` produced **Pasty Grease** when its exact-rhyme request used the unrestricted fallback.

The [post-sprint cosmetic record](v1.1-post-sprint-cosmetics.md) and [production release record](releases/v1.1.0.md) document the work after the timed sprint.

## Traditional naming parity

The `v1.0.0` tag provides the reference browser script. The release verifier compares that script with the v1.1 browser's generator using the frozen Traditional JSON. It compares the exact generated name for every six-digit RGB color from `#000000` to `#FFFFFF`.

| Measurement | Result |
| --- | ---: |
| RGB inputs compared | 16,777,216 |
| Naming mismatches | 0 |
| Exact color anchors preserved | 5 |
| Neutral name entries preserved in order | 30 |
| Chromatic name entries preserved in order | 300 |

The exhaustive comparison passed both during extraction in commit `5ae2912` and against the v1.1 generator. The verifier checks anchor names, lowercase and whitespace normalization for anchor inputs, and rejection of malformed hex values. The release tests also match the tagged browser files against their original hashes and all seven frozen vocabulary files against their preflight SHA-256 hashes.

Run the release suite with exhaustive parity from the repository root using PowerShell.

```powershell
$env:PAINT_FICTION_EXHAUSTIVE = '1'
node --test tools/development.test.mjs
Remove-Item Env:PAINT_FICTION_EXHAUSTIVE
```

Run the same command without the environment variable for the regular 4,096-color parity check. The original extraction verifier remains available.

```text
node tools/extract-traditional.mjs --all-colors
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

The actual generator passed the 4,100-color sample in each experimental dimension. Tests checked selected roles, repeatability with normalized input, distinct lexical entries, and phonetic matches. For each realized fallback, the test searched the chosen pairing and confirmed it had no eligible exact-rhyme pair. Generator fixtures exercised the family and fully dimensional fallbacks and normalized duplicate exclusion for unrestricted, matched, and fallback selections.

| Selection | Expected | Observed across 16,400 cases |
| --- | --- | ---: |
| Perceptual + dimensional | 35% | 5,822 (35.5%) |
| Dimensional + dimensional | 45% | 7,365 (44.9%) |
| Dimensional + associative | 20% | 3,213 (19.6%) |
| Unrestricted requested | 65% | 10,795 (65.8%) |
| Alliteration requested | 25% | 3,998 (24.4%) |
| Exact rhyme requested | 10% | 1,607 (9.8%) |

Of the constrained requests, 5,601 were satisfied and four used the unrestricted fallback. All four dimensions produced both satisfied alliteration and satisfied exact rhyme. The four observed fallbacks were Grunge exact-rhyme requests, including `#CBF9BA`, which produced **Pasty Grease**.

The development CLI records color, dimension, chosen pairing, requested preference, realized outcome, name, and vocabulary version. Its generator uses the same versioned banks and selection code as the browser.

```text
node tools/trace-name.mjs "#CBF9BA" grunge
```

The experimental seed joins normalized uppercase hex, dimension ID, and vocabulary version with colons. The `semantic` and `phonetic` salts select their respective buckets independently. The `match` and `unrestricted` salts select a distinct pair in modifier-then-noun vocabulary order. Each eligible pair appears once, even when several pronunciation keys match. A missing match uses the same unrestricted selection rule as an unrestricted request.

## Browser acceptance

Chrome 158 passed at 1280 × 800 desktop and at 390 × 844 and 320 × 568 emulated mobile viewports. The checks covered the default name, selector order and keyboard use, automatic color and dimension updates, the swatch and hex output, the live result, and a delayed vocabulary response. The page loaded Traditional independently, made only same-origin requests, and fit without scrolling at all three viewports. Captured layouts were inspected at each size.

```text
node --test tools/browser.test.mjs
```

The test starts a loopback static server and uses an installed Chromium browser. Set `PAINT_FICTION_CHROMIUM` to override the detected executable.
