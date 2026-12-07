# Local WordNet acquisition and validation

`oewn_index.py` loads the pinned Open English WordNet 2025 Edition archive into an in-memory index. It supports case-insensitive lemma lookup with source spelling, grammatical classifications, sense keys, synset IDs, and one-hop graph traversal. It handles numbered grammatical records and satellite adjective records. The optional compressed cache is development data.

The index checks the original archive's SHA-256 on every run. A new cache is written on a cold run when a cache path is supplied. The bundled Steam Punk validation measured 41.85 seconds for a fresh source parse and 2.03 seconds for loading the cache. The final acquisition files were byte-identical across both runs.

Choose a local cache path and pass it to `WordNet(archive, cache)` in an acquisition script. Use the pinned source archive, Python 3.12, and PyYAML 6.0.2 with libyaml. The cache can be regenerated from the archive.

## Steam Punk reproduction

Use the provisional acquisition ZIP, original WordNet ZIP, and the `cmudict.dict` and `LICENSE` files from the pinned CMUdict 1.1.3 wheel. Run this command from the repository root with a new output directory:

~~~text
python tools/acquisition/finalize_steampunk.py <wordnet-zip> <provisional-zip> <cmudict-data-dir> vocabulary/source/steam-punk/editorial-decisions.json <output-dir> --index-cache <local-cache-path>
~~~

`explore_steampunk.py` reproduces the broader exploration from the provisional ZIP and source archive. The finalizer checks the chosen graph paths again. The [Steam Punk review records](../../vocabulary/source/steam-punk/README.md) include the original prompt, source fingerprints, replacement log, measurements, and editorial sample.
