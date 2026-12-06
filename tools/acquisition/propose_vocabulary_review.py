"""Prepare reviewed vocabulary records; preserve submitted banks and unresolved proposals."""
from collections import Counter
from pathlib import Path
import json
import sys

from oewn_index import WordNet, ARCHIVE_SHA256
from finalize_steampunk import read_pronunciations, CMUDICT_SHA256, OEWN_COMMIT

OX_EDITS = (
    ("ceramic", "earthen", "02916363-a", "Replace the adjective copy of a shared spelling while preserving the original noun and adjective quotas."),
    ("hand-me-down", "bygone", "01733151-s", "Replace the adjective copy of a shared spelling while preserving the original noun and adjective quotas."),
)
OX_NOUN_EDITS = (
    ("Frisbee", "discus", "03211323-n", "Use the pinned WordNet noun sense for a disk used in throwing competitions; flying disc and flying disk are absent."),
    ("thermos", "vacuum flask", "04525427-n", "Use the source-verified generic name for the insulated vessel."),
)
ASSOC_APPROVED = (
    ("thermos", "vacuum flask", "04525427-n", "Use a verified generic surface form for the domestic object."),
    ("column", "colonnade", "03075164-n", "Use a specific architectural structure in the place of the submitted chromatography sense."),
    ("form", "form", "06485234-n", "Use the printed document sense for Bureaucracy and institutions."),
    ("bowl", "bowl", "02884435-n", "Use the household vessel sense for Domestic life."),
    ("bill", "corkage", "13329017-n", "Use a specific restaurant charge in the place of the submitted cutting-tool sense."),
    ("Host", "host", "10206749-n", "Use the person who welcomes guests sense for Food and hospitality."),
)

def input_json(root, filename):
    return json.loads((root / filename).read_text(encoding="utf-8"))


def save(root, filename, value):
    (root / filename).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def apply_edits(data, edits, role, index, dictionary):
    rows = data["records"]
    audit = []
    for old, spelling, sid, reason in edits:
        row = next(row for row in rows if row["entry"] == old and row["pos"] == role)
        found = index.match(spelling, role, sid)
        if not found or found["entry"] != spelling:
            raise ValueError(f"Invalid OEWN spelling, class, or sense: {spelling} ({sid})")
        sense_keys = [key for key, actual in zip(found["sense_keys"], found["synset_ids"], strict=True) if actual == sid]
        pronunciations = dictionary.get(spelling.casefold(), [])
        audit.append({
            "submitted_entry": old, "territory": row["territory"], "submitted_synsets": row["synset_ids"],
            "proposal": spelling, "verified_synset": sid, "reason": reason,
        })
        row.pop("graph_path", None)
        row.update(entry=spelling, source_entry_file=found["source_entry_file"],
                   sense_keys=sense_keys, synset_ids=[sid] * len(sense_keys), selection="editorial seed matched to source",
                   pronunciations=pronunciations, pronunciation_source="CMUdict 1.1.3 exact headword" if pronunciations else None)
    assert len({row["entry"].casefold() for row in rows}) == len(rows)
    counts = data["counts"]
    totals = Counter(row["grammatical_category"] for row in rows)
    assert totals["noun"] == counts["categories"]["noun"] and totals["adjective"] == counts["categories"]["adjective"]
    counts["exact_pronunciation_entries"] = sum(bool(row["pronunciations"]) for row in rows)
    counts["missing_pronunciation_entries"] = len(rows) - counts["exact_pronunciation_entries"]
    counts["graph_discoveries"] = sum(row["selection"] == "graph discovery" for row in rows)
    counts["editorial_seed_matches"] = len(rows) - counts["graph_discoveries"]
    return audit


def main(args):
    downloads, cache, cmudict_data, root = map(Path, args)
    index = WordNet(downloads / "english-wordnet-2025-edition.zip", cache)
    assert index.commit == OEWN_COMMIT
    dictionary = read_pronunciations(cmudict_data / "cmudict.dict")

    oxytocin = input_json(root, "oxytocin-normalized.json")
    oxytocin_edits = apply_edits(oxytocin, OX_EDITS, "a", index, dictionary)
    oxytocin_edits.extend(apply_edits(oxytocin, OX_NOUN_EDITS, "n", index, dictionary))
    save(root, "oxytocin-revised-normalized.json", oxytocin)

    associative = input_json(root, "associative-normalized.json")
    approved = apply_edits(associative, ASSOC_APPROVED, "n", index, dictionary)
    save(root, "associative-revised-normalized.json", associative)
    save(root, "editorial-decisions-approved.json", {
        "approved_edits": {"oxytocin": oxytocin_edits, "associative": approved},
        "normalizations": {
            "oxytocin": ["Exact spelling sense keys", "Stress-free rhyme keys from pinned CMUdict"],
            "perceptual": ["Pinned-source phonetic key ordering for brooch and misshapen"],
        },
        "creative_acceptance": {"goth": "accepted", "oxytocin": "accepted after approved name corrections", "associative": "accepted after approved edits", "perceptual": "targeted review pending acceptance"},
        "synonym_policy": "Preserve distinct lexical expressions; semantic overlap alone is not an exclusion.",
        "source_sha256": {"wordnet_archive": ARCHIVE_SHA256, "cmudict_data": CMUDICT_SHA256},
        "release_status": "Goth, Oxytocin, and Shared Associative accepted for local staging; Shared Perceptual pending final acceptance",
    })


if __name__ == "__main__":
    main(sys.argv[1:])
