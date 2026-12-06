# Validation snapshots

`source_records_500.json` contains the exact source facts retained from the project-established OEWN 2025 interchange. `perceptual_assignments_500.json` contains editorial perceptual judgments only. Keeping these separate prevents editorial classifications from being mistaken for WordNet facts.

For a fresh archive check, run:

```bash
python scripts/validate_oewn_archive.py /path/to/english-wordnet-2025-edition.zip validation/source_records_500.json
```

The validator requires PyYAML and checks both the archive fingerprint and all retained sense-key/synset-ID arrays.
