# Shared Perceptual targeted editorial review

**Final creative acceptance granted.** This pass preserves the submitted 500-word lexicon. It reviews the four flagged examples and similar patterns, including color attributed to entire shops or venues, objects assigned all moods of a single hue, and vivid assignments for materials whose typical cues are muted, pale, or neutral.

The [reassignment ledger](perceptual-reassignment-proof.json) lists each change and its reason. Across 49 existing entries, the proposal removes 240 exact-bucket memberships and adds eight. It preserves hue-neutral and tactile fallback vocabulary. The 500 source records and original pronunciation records remain intact.

| Check | Submitted | Accepted |
| --- | ---: | ---: |
| Unique modifiers | 500 | 500 |
| Reachable exact buckets covered | 65 of 65 | 65 of 65 |
| Smallest exact pool | 8 | 8 |
| Largest exact pool | 130 | 132 |
| Total bucket assignments | 3,549 | 3,317 |
| Chromatic fallback families | 10 | 10 |
| Entries per family fallback | 116 | 116 |
| Entries with exact CMUdict records | 332 | 332 |
| Entries added or replaced | 0 | 0 |

The verifier compares the proposed membership to all exact buckets proven reachable by the exhaustive 16,777,216-color check. The pale coral, green, lime, magenta, orange, and red pools still hold eight each. Every reassigned entry retains an exact bucket. The converter reproduced byte-identical previews.

## Representative decisions

| Entry | Bucket in the proposal | Reason |
| --- | --- | --- |
| delicatessen, grocery store | neutral:mid | Retain the quieter association with counter, shelf, and display hardware. Remove the three exact teal assignments for each venue. |
| deadbolt | yellow:classic, neutral:mid | Keep the brass and steel associations. Remove yellow:deep. |
| hair curler | neutral:mid | Metal rollers and clips give a stronger cue than salon packaging. Remove all six magenta assignments. |
| diner | teal:classic | A retro enamel or vinyl interior gives the association some specificity. Remove the bright and pale extremes. |
| laundry | blue:pale, blue:muted, neutral:white | Bluing, faded wash, and white linens. Drop the generic institutional teal and strong blues. |
| curtain | neutral:pale | Pale sheer fabric and diffused window light. |
| drape | violet:deep | Heavy dyed stage fabric supports one dark, saturated hue. |
| rubber band | yellow:muted | Natural amber-tan rubber replaces the generic lime palette. |
| hard hat | yellow:bright, yellow:classic | Keep the recognizable safety-yellow cue. |
| dishwater | blue:pale, blue:muted | Cloudy gray-blue rinse water. |
| soap powder | neutral:white | Preserve the white powder cue without the package-color association. |
| copper, oxidation | teal:muted and teal:classic among retained pools | Preserve blue-green patina and drop teal:bright. |
| snowplow | orange:bright among retained pools, plus neutral:mid | Preserve conspicuous paint and add the steel blade cue. |
| drainboard | teal:pale, neutral:white among retained pools | Keep the enamel and porcelain associations. |
| dry rot | orange:muted among retained pools | Keep the weathered wood association. |

Reproduce after running the existing pinned-source audit:

~~~text
node tools/acquisition/review-perceptual-assignments.mjs <audit-output>/perceptual-normalized.json vocabulary/review/v1.1-acquisition-review/classifier-buckets.json vocabulary/review/v1.1-acquisition-review/perceptual-targeted-review/perceptual-reassignments.json <review-output>
~~~

The accepted assignments are frozen in the [combined shared bank](../../../runtime/v1.1-vocabulary-1/shared.json). The full [conversion proof](../accepted/frozen-bundle-proof.json) records the byte hashes for the local staged bundle.
