# Validation report

- The OEWN ZIP and the underlying CMUdict 1.1.3 data matched the fingerprints carried forward from the Grunge acquisition. The OEWN ZIP comment matched the 2025 Edition source commit.
- All 1,000 final lexical records have source-verified spelling, grammatical class, sense keys, and synset identifiers. The 48 graph records retain an actual directed source path and target membership. No generated word or guessed pronunciation was admitted.
- The clean source parse and the cached finalization produced byte-identical acquisition outputs, including the lexical JSON, CSV, review sample, counts, change log, and license files. On this Windows machine the cold index was ready in 41.85 seconds. The comparable cached index was ready in 2.03 seconds. The compressed cache is 12,354,125 bytes.
- The unchanged Paint Fiction runtime converter passed. Its output is recorded in converter_validation.json. The JSON and CSV retain all pronunciations and agree row for row. The 50-entry editorial sample contains 35 nouns and 15 adjectives.
- Status: verified for owner editorial review. Application integration and production acceptance are pending.
