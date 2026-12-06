#!/usr/bin/env python3
from __future__ import annotations
import argparse, csv, hashlib, json, re
from pathlib import Path


def mk(s: str) -> str:
    return re.sub(r"[-\s]+", " ", re.sub(r"\s+", " ", s.strip().lower()))


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("bundle", type=Path)
    ap.add_argument("--data-only", action="store_true", help="validate generated data files without documentation files")
    a = ap.parse_args()
    p = a.bundle

    required = [
        "oxytocin_vocabulary.json",
        "oxytocin_vocabulary.csv",
        "editorial_sample_50.csv",
        "counts.json",
    ]
    if not a.data_only:
        required += ["README.md", "editorial_search_seeds.json", "SOURCES.md", "source_manifest.json"]
    missing = [x for x in required if not (p / x).exists()]
    assert not missing, f"missing files: {missing}"

    data = json.loads((p / "oxytocin_vocabulary.json").read_text(encoding="utf-8"))
    counts = json.loads((p / "counts.json").read_text(encoding="utf-8"))
    nouns = data["nouns"]
    mods = data["modifiers"]
    all_ = nouns + mods

    assert data["schema_version"] == "paint-fiction-vocabulary-interchange-1"
    assert len(nouns) == 700 and len(mods) == 300 and len(all_) == 1000
    assert counts["total"] == 1000 and counts["nouns"] == 700 and counts["modifiers"] == 300
    assert counts["unique_terms_within_pool"] == 1000
    assert sum(counts["categories"].values()) == 1000
    assert counts["discovery"]["direct_seed_matching"] + counts["discovery"]["lexical_graph_exploration"] == 1000

    keys = [(e["pos"], mk(e["term"])) for e in all_]
    assert len(keys) == len(set(keys)), "duplicate terms within a grammatical pool"
    assert all(e["source"]["dataset"] == "Open English WordNet" for e in all_)
    assert all(e["source"]["version"] == "2025-edition" for e in all_)
    assert all(e["source"]["synset_id"] for e in all_)
    assert all(e["source"]["sense_keys"] for e in all_), "every selected OEWN lemma must retain at least one sense key"
    assert all(e["discovery"]["method"] in {"direct_seed", "graph"} for e in all_)
    assert counts["ai_generated_vocabulary_additions"] == 0

    available = [e for e in all_ if e["phonetics"]["available"]]
    unavailable = [e for e in all_ if not e["phonetics"]["available"]]
    assert len(available) == counts["phonetics"]["exact_cmudict_entries"] == 642
    assert len(unavailable) == counts["phonetics"]["missing_cmudict_entries"] == 358
    assert counts["phonetics"]["synthesized_pronunciations"] == 0
    assert all(e["phonetics"]["match_type"] == "exact_entry" and e["phonetics"]["primary"] for e in available)
    assert all(e["phonetics"]["match_type"] is None and e["phonetics"]["primary"] is None and not e["phonetics"]["alternatives"] for e in unavailable)

    with (p / "oxytocin_vocabulary.csv").open(encoding="utf-8", newline="") as f:
        assert sum(1 for _ in csv.DictReader(f)) == 1000
    with (p / "editorial_sample_50.csv").open(encoding="utf-8", newline="") as f:
        assert sum(1 for _ in csv.DictReader(f)) == 50

    print("VALID: 1000 unique OEWN-backed entries (700 nouns / 300 modifiers).")
    print("OEWN sense-key coverage: 100.0%")
    print("phonetic coverage:", counts["phonetics"]["coverage_percentage"])
    print("graph discovery:", counts["discovery"]["lexical_graph_percentage"])
    print("sha256 oxytocin_vocabulary.json:", sha(p / "oxytocin_vocabulary.json"))


if __name__ == "__main__":
    main()
