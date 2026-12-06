"""Validate and enrich the Steam Punk review bundle without using application code."""
import argparse
import csv
import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter
from zipfile import ZipFile

from oewn_index import ARCHIVE_SHA256, WordNet

CMUDICT_SHA256 = "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22"
OEWN_COMMIT = "dc343f2683279ecbb13fab4e2fd778d7b162d287"
LEXICAL_SOURCE = "Open English WordNet 2025"
DIRECT = "editorial seed matched to source"
GRAPH = "graph discovery"
PHONE = re.compile(r"[A-Z]+[012]?")


def read_pronunciations(path):
    if sha256(path.read_bytes()).hexdigest() != CMUDICT_SHA256:
        raise ValueError("CMUdict data does not match the 1.1.3 pinned fingerprint")
    pronunciations = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", maxsplit=1)[0].strip()
        if not line or line.startswith(";;;"):
            continue
        spelling, *phones = line.split()
        if not phones or not all(PHONE.fullmatch(phone) for phone in phones):
            raise ValueError(f"Unexpected CMUdict phonemes for {spelling}")
        lemma = re.sub(r"\([0-9]+\)$", "", spelling).casefold()
        if any(phone.endswith(("0", "1", "2")) for phone in phones):
            stresses = [index for index, phone in enumerate(phones) if phone.endswith(("1", "2"))]
        else:
            stresses = []
        clean = [phone.rstrip("012") for phone in phones]
        pronunciations.setdefault(lemma, []).append({
            "arpabet": " ".join(phones),
            "initial_sound": clean[0],
            "rhyme_key": " ".join(clean[stresses[-1]:]) if stresses else None,
            "syllable_count": sum(phone.endswith(("0", "1", "2")) for phone in phones),
        })
    return pronunciations


def graph_path(index, record, territory, prompt):
    for seed_pos in ("n", "a"):
        seed = index.match(prompt["seed"], seed_pos)
        if seed is None:
            continue
        for member, seed_id, relation, target in index.neighbors(seed):
            if member.casefold() != record["entry"].casefold() or target not in record["synset_ids"]:
                continue
            if prompt.get("relation", relation) != relation or prompt.get("target_synset", target) != target:
                continue
            return {
                "seed_territory": territory, "seed": seed["entry"], "seed_synset": seed_id,
                "relation": relation, "target_synset": target,
            }
    raise ValueError(f"No specific source graph path for {record['entry']!r} from {prompt['seed']!r}")


def resolve_records(index, provisional, editorial, pronunciations):
    entries = []
    reread = set()
    changes = []
    used = set()
    with ZipFile(provisional) as source:
        rows = json.loads(source.read("steampunk_vocabulary.json"))
        counts = json.loads(source.read("counts.json"))
    decisions = editorial["replacements"]
    for row in rows:
        original = row["entry"]
        wanted, territory = row["pos"], row["territory"]
        original_match = index.match(original, wanted)
        decision = decisions.get(original)
        word = decision["entry"] if decision else original
        found = index.match(word, wanted)
        if found is None:
            raise ValueError(f"Invalid source spelling or part of speech: {word!r} ({wanted})")
        key = found["entry"].casefold()
        if key in used:
            raise ValueError(f"Duplicate lexical spelling {found['entry']!r}")
        used.add(key)
        found.update(
            territory=territory, lexical_source=LEXICAL_SOURCE,
            grammatical_category="noun" if wanted == "n" else "adjective",
            source_validation="verified_oewn_2025_entry",
            selection=DIRECT,
        )
        if decision is not None:
            reread.add(original)
            changes.append({
                "provisional": original, "replacement": found["entry"], "territory": territory,
                "reason": decision.get("reason") or (
                    "editorial replacement" if original_match else
                    "required grammatical class unavailable" if index.lemmas.get(original.casefold()) else
                    "spelling absent from pinned source"
                ),
            })
            if "graph" in decision:
                found["graph_path"] = graph_path(index, found, territory, decision["graph"])
                found["selection"] = GRAPH
        found["pronunciations"] = pronunciations.get(key, [])
        found["pronunciation_source"] = "CMUdict 1.1.3 exact headword" if found["pronunciations"] else None
        entries.append(found)

    if reread != decisions.keys():
        raise ValueError(f"Unused editorial decisions: {decisions.keys() - reread}")
    noun_territories = Counter(record["territory"] for record in entries if record["pos"] == "n")
    adjective_territories = Counter(record["territory"] for record in entries if record["pos"] in ("a", "s"))
    if (noun_territories != counts["noun_territory_counts"]
            or adjective_territories != counts["modifier_territory_counts"]
            or len(entries) != 1000):
        raise ValueError("The approved lexical counts or provisional territory quotas changed")
    return entries, changes, noun_territories, adjective_territories


def sample_review(entries, noun_territories, adjective_territories):
    sampler = Random(2025)
    selection = []
    for category, territories in (("noun", noun_territories), ("adjective", adjective_territories)):
        # One twentieth of each category, apportioned by largest fractional remainder.
        quotas = {name: count // 20 for name, count in territories.items()}
        remaining = sum(territories.values()) // 20 - sum(quotas.values())
        for name in sorted(territories, key=lambda key: (-(territories[key] % 20), key))[:remaining]:
            quotas[name] += 1
        for territory, quota in quotas.items():
            pool = [entry for entry in entries if entry["territory"] == territory]
            discoveries = [entry for entry in pool if entry["selection"] == GRAPH]
            if discoveries:
                selected = sampler.choice(discoveries)
                selection.append(selected)
                pool.remove(selected)
                quota -= 1
            selection.extend(sampler.sample(pool, quota))
    assert len(selection) == 50
    return selection


def dump_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def dump_csv(path, entries):
    fields = (
        "entry", "pos", "grammatical_category", "territory", "lexical_source", "selection",
        "source_validation", "source_entry_file", "source_pos_keys", "sense_keys", "synset_ids",
        "graph_path", "pronunciation_source", "initial_sound", "rhyme_key", "syllable_count", "pronunciations",
    )
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for entry in entries:
            variant = next(iter(entry["pronunciations"]), {})
            row = {**entry, **{key: variant.get(key) for key in ("initial_sound", "rhyme_key", "syllable_count")}}
            for field in ("source_pos_keys", "sense_keys", "synset_ids", "graph_path", "pronunciations"):
                row[field] = json.dumps(row[field], ensure_ascii=False) if field in row else ""
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wordnet_zip", type=Path)
    parser.add_argument("provisional_zip", type=Path)
    parser.add_argument("cmudict_data_dir", type=Path)
    parser.add_argument("editorial_json", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--index-cache", type=Path)
    args = parser.parse_args()

    start = perf_counter()
    index = WordNet(args.wordnet_zip, args.index_cache)
    print(f"WordNet index ready in {perf_counter() - start:.2f}s", flush=True)
    if index.commit != OEWN_COMMIT:
        raise ValueError("The WordNet archive comment does not match the pinned commit")
    pronunciations = read_pronunciations(args.cmudict_data_dir / "cmudict.dict")
    editorial = json.loads(args.editorial_json.read_text(encoding="utf-8"))
    entries, changes, nouns, adjectives = resolve_records(index, args.provisional_zip, editorial, pronunciations)
    graph_count = sum(entry["selection"] == GRAPH for entry in entries)
    phonetic_count = sum(bool(entry["pronunciations"]) for entry in entries)
    stats = {
        "total": len(entries), "categories": {"noun": sum(nouns.values()), "adjective": sum(adjectives.values())},
        "source_pos": dict(Counter(entry["pos"] for entry in entries)), "territories": dict(nouns + adjectives),
        "oewn_source_validated_entries": len(entries), "wordnet_lexical_entries": index.entry_count,
        "wordnet_casefold_lookup_keys": len(index.lemmas), "wordnet_synsets": len(index.synsets),
        "exact_pronunciation_entries": phonetic_count, "missing_pronunciation_entries": len(entries) - phonetic_count,
        "phonetic_coverage_percent": 100 * phonetic_count / len(entries),
        "entries_with_alternate_pronunciations": sum(len(entry["pronunciations"]) > 1 for entry in entries),
        "pronunciation_variants": sum(len(entry["pronunciations"]) for entry in entries),
        "multiword_or_hyphenated_entries": sum(" " in entry["entry"] or "-" in entry["entry"] for entry in entries),
        "graph_discoveries": graph_count, "editorial_seed_matches": len(entries) - graph_count,
        "graph_discovery_percent": 100 * graph_count / len(entries),
        "replacement_reasons": dict(Counter(change["reason"] for change in changes)),
        "ai_generated_additions": 0,
        "wordnet_archive_sha256": ARCHIVE_SHA256, "cmudict_data_sha256": CMUDICT_SHA256,
        "cmudict_package_version": "1.1.3",
    }
    if graph_count == 0:
        raise ValueError("At least one final entry must have genuine graph-discovery provenance")
    output = args.output_dir
    output.mkdir(parents=True, exist_ok=True)
    dump_json(output / "steampunk_vocabulary.json", entries)
    dump_csv(output / "steampunk_vocabulary.csv", entries)
    dump_csv(output / "editorial_sample_50.csv", sample_review(entries, nouns, adjectives))
    dump_json(output / "counts.json", stats)
    dump_json(output / "editorial_replacements.json", changes)
    dump_json(output / "source_fingerprints.json", {
        "wordnet_tag": "2025-edition", "wordnet_commit": index.commit, "wordnet_archive_sha256": ARCHIVE_SHA256,
        "cmudict_data_sha256": CMUDICT_SHA256, "cmudict_package_version": "1.1.3",
        "provisional_archive_sha256": sha256(args.provisional_zip.read_bytes()).hexdigest(),
    })
    with ZipFile(args.wordnet_zip) as source:
        for filename, output_name in (
            ("LICENSE.md", "wordnet_LICENSE.md"), ("WNDB_License.txt", "wordnet_WNDB_License.txt"),
            ("citation.bib", "wordnet_citation.bib"),
        ):
            (output / output_name).write_bytes(source.read(index.root + filename))
    with ZipFile(args.provisional_zip) as source:
        (output / "editorial_search_seeds.md").write_bytes(source.read("editorial_search_seeds.md"))
    (output / "cmudict_LICENSE.txt").write_bytes((args.cmudict_data_dir / "LICENSE").read_bytes())
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
