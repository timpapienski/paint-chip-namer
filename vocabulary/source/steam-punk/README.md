# Steam Punk acquisition and runtime staging

**Status** — Source-validated, editorially accepted, and runtime-ready. The local `steam-punk-1` bundle includes the bank and its license notices. The owner accepted the 50-entry [editorial sample](editorial_sample_50.csv) without revisions after technical verification.

The [interchange JSON](steam-punk_vocabulary.json) and [CSV](steam-punk_vocabulary.csv) are byte-identical to their counterparts in `paint-fiction-steampunk-validated.zip`. The files were renamed to match the converter's dimension ID. The ZIP's SHA-256 is `88384ac683f6a09273c9d7cf8e9db4f6452d90ccb68df6b7cc0f2dd3ed897eb4`.

The preserved acquisition records include the [original prompt](acquisition_prompt.md), [source fingerprints](source_fingerprints.json), [editorial decisions](editorial-decisions.json), [replacement log](editorial_replacements.json), [validation and timing measurements](VALIDATION.md), and [counts](counts.json). The [reusable local tools](../../../tools/acquisition/README.md) reproduce source validation and phonetic enrichment.

## Runtime reproducibility

The unchanged converter produced two byte-identical outputs in independent directories. Its result also matched the [accepted converter verification](converter_validation.json). The staged runtime bank preserves source order and contains 1,000 unique lexical entries, with 700 nouns available as both head nouns and noun adjuncts and 300 adjective entries. It retains the exact-headword phonetic keys for 790 entries, including alternative pronunciations for 75 entries. The 210 entries without pronunciations remain eligible.

Run this command from the repository root to verify the immutable staging files:

~~~text
node tools/convert-vocabulary.mjs steam-punk vocabulary/source/steam-punk vocabulary/runtime/steam-punk-1
~~~

| Staged file | SHA-256 |
| --- | --- |
| [steam-punk.json](../../runtime/steam-punk-1/steam-punk.json) | `7f3a59ebd0abb189e08bef7817e80610b7eda04756c4b19b8cfb2dc1778e9757` |
| [notices.json](../../runtime/steam-punk-1/notices.json) | `2857261f97c7f97748425d96c86bfbc2b44bba5b920b823d6448b8107402e4d3` |
