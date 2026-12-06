"""Audit the four supplied Paint Fiction bundles and reconcile their interchange records."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
import json
from pathlib import Path, PurePosixPath
import re
import unicodedata
from zipfile import ZipFile

from oewn_index import ARCHIVE_SHA256, WordNet
from finalize_steampunk import read_pronunciations, CMUDICT_SHA256, OEWN_COMMIT

BUNDLES = {
    "goth": ("paint-fiction-goth.zip", "paint-fiction-goth", "prompt-goth-vocabulary-acquisition.txt"),
    "oxytocin": ("paint_fiction_oxytocin_vocabulary_acquisition.zip", "oxytocin_bundle", "prompt-oxytocin-vocabulary-acquisition.txt"),
    "perceptual": ("paint-fiction-shared-perceptual-vocabulary.zip", "paint-fiction-shared-perceptual-vocabulary", "prompt-shared-perceptual-vocabulary-acquisition.txt"),
    "associative": ("paint-fiction-shared-associative-provisional.zip", "associative", "prompt-shared-associative-vocabulary -acquisition.txt"),
}
SOURCE = "Open English WordNet 2025"
DIRECT = "editorial seed matched to source"
GRAPH = "graph discovery"
WORDNET_FILES = {"oewn": "LICENSE.md", "princeton": "WNDB_License.txt", "citation": "citation.bib"}


def key(text):
    return unicodedata.normalize("NFC", text).casefold()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def split_record(label, row):
    """Read submitted sense claims without replacing a selected sense with a default."""
    if label == "goth":
        wn, d, p = row["wordnet"], row["discovery"], row["phonetics"]
        claims = ([wn["synsetId"]] * len(wn["senseKeys"]), wn["senseKeys"], wn["lexfile"], row["definition"])
        prons = [p, *p["alternativePronunciations"]] if p["available"] else []
        variants = [{"arpabet": q["arpabet"], "initial_sound": q["initialSound"],
                     "rhyme_key": q["rhymeKey"], "syllable_count": q["syllables"]} for q in prons]
        return row["word"], row["pos"], row["territory"], claims, d["method"] == "graph", d["seed"], d["relationship"], None, variants
    if label == "oxytocin":
        wn, d, p = row["source"], row["discovery"], row["phonetics"]
        claims = ([wn["synset_id"]] * len(wn["sense_keys"]), wn["sense_keys"], wn["lexfile"], wn["definition"])
        prons = [p["primary"], *p["alternatives"]] if p["available"] else []
        variants = [{"arpabet": q["arpabet"], "initial_sound": q["initial"], "rhyme_key": q["rhyme_key"],
                     "syllable_count": q["syllable_count"]} for q in prons]
        return row["term"], row["pos"], d["category"], claims, d["method"] == "graph", d["seed"], d["relation"], None, variants
    if label == "perceptual":
        wn, p = row["wordnet"], row["phonetics"]
        claims = (wn["synset_ids"], wn["sense_keys"], None, None)
        return row["text"], row["grammatical_class"], row["source_territory"], claims, wn["acquisition_method"] == GRAPH, None, None, wn.get("graph_path"), p["pronunciations"]
    claims = ([row["synset_id"]], [row["sense_key"]], row["lexical_file"], row["definition"])
    variants = [{"arpabet": " ".join(q["arpabet"]), "initial_sound": q["initial"], "rhyme_key": q["rhyme"],
                 "syllable_count": q["syllable_count"]} for q in row["pronunciations"]]
    return row["text"], row["grammatical_class"], row["semantic_territory"], claims, row["discovery_method"] == "graph_discovery", row["editorial_seed"], None, row["graph_path"], variants


def source_matches(index, spelling, wanted=None):
    pattern = {"n": "n", "a": "[as]", None: "[nasvr]"}[wanted]
    for form, parts, filename in index.lemmas.get(key(spelling), ()):
        for pos, content in parts.items():
            if re.fullmatch(pattern + r"(?:-[0-9]+)?", pos):
                for sense in content.get("sense", ()):
                    yield form, filename, pos, sense["id"], sense["synset"]


def edge(index, start, relation, end):
    if start not in index.synsets or end not in index.synsets:
        return False
    if relation == "synonym":
        return start == end
    if relation.startswith("inverse:"):
        return end in index.synsets and start in index.synsets[end].get(relation.split(":", 1)[1], ())
    inverse_alias = {"hyponym": "hypernym", "holo_part": "mero_part", "holo_member": "mero_member",
                     "holo_substance": "mero_substance", "similar_reverse": "similar", "also_reverse": "also"}
    return (end in index.synsets[start].get(relation, ()) or
            start in index.synsets[end].get(inverse_alias.get(relation, ""), ()))


def graph_trace(index, territory, seed, relation, path, targets):
    if isinstance(path, dict):
        seed = path["seed"]
        path = [{"from": path["seed_synset"], "relation": path["relation"], "to": path["target_synset"]}]
    seeds = list(dict.fromkeys(item[-1] for item in source_matches(index, seed)))
    if path is None:
        path = next((({"from": start, "relation": relation, "to": target},)
                     for start in seeds for target in targets if edge(index, start, relation, target)), ())
    if not path or path[0]["from"] not in seeds or path[-1]["to"] not in targets:
        return None
    previous = path[0]["from"]
    for hop in path:
        if hop["from"] != previous or not edge(index, previous, hop["relation"], hop["to"]):
            return None
        previous = hop["to"]
    return {"seed_territory": territory, "seed": seed, "seed_synset": path[0]["from"],
            "relation": path[0]["relation"], "target_synset": previous, "hops": list(path)}


def legal_files(zipped, root, pins):
    provided = {name[len(root)+1:]: zipped.read(name) for name in zipped.namelist()
                if not name.endswith("/") and (
                    name.startswith(root + "/licenses/") or PurePosixPath(name).name in ("WORDNET_LICENSE.md", "CMUDICT_LICENSE.txt")
                )}
    matches = {kind: [path for path, raw in provided.items()
                     if raw.replace(b"\r\n", b"\n").rstrip() == exact.replace(b"\r\n", b"\n").rstrip()]
               for kind, exact in pins.items()}
    return {"matches_pinned_notices": matches, "supplied": sorted(provided)}


def archive_checks(zipped, root):
    names = set(zipped.namelist())
    manifest = next((f for f in ("MANIFEST.sha256", "BUNDLE_SHA256SUMS.txt", "MANIFEST.json") if root + "/" + f in names), None)
    if not manifest:
        return {"manifest": None, "files_checked": 0, "mismatches": []}
    raw = zipped.read(root + "/" + manifest).decode("utf-8-sig")
    files = (
        [(entry["path"], entry["sha256"]) for entry in json.loads(raw)["files"]]
        if manifest.endswith(".json") else
        [(file.removeprefix("*").removeprefix("./"), digest) for digest, file in (line.split(maxsplit=1) for line in raw.splitlines() if line.strip())]
    )
    mismatches = [file for file, digest in files if root + "/" + file not in names or
                  sha256(zipped.read(root + "/" + file)).hexdigest() != digest]
    return {"manifest": manifest, "files_checked": len(files), "mismatches": mismatches}


def audit_bundle(index, dictionary, label, bundle, root, pins):
    def get(filename):
        return bundle.read(root + "/" + filename).decode("utf-8-sig")
    data = json.loads(get(label + "_vocabulary.json"))
    if label == "oxytocin":
        rows = data["nouns"] + data["modifiers"]
        assert all(row["pos"] == "noun" for row in data["nouns"])
        assert all(row["pos"] == "modifier" for row in data["modifiers"])
    else:
        rows = data if isinstance(data, list) else data["entries"]
    sample = list(csv.DictReader(io.StringIO(get("editorial_sample_50.csv"))))
    csv_mirror = list(csv.DictReader(io.StringIO(get(label + "_vocabulary.csv"))))
    assert len(sample) == 50
    assert len(csv_mirror) == len(rows)
    report = defaultdict(list)
    entries, records, review, assignments = [], defaultdict(list), [], {}
    territory_senses = defaultdict(Counter)
    selected_synsets = defaultdict(list)
    all_member_synsets = defaultdict(list)
    for row in rows:
        text, gram, territory, (synsets, senses, lexfile, gloss), graph, seed, relation, hops, original_prons = split_record(label, row)
        wanted = {"noun": "n", "noun_adjunct": "n", "adjective": "a", "modifier": "a"}[gram]
        assert text.strip() == text
        if records[key(text)]:
            report["duplicate_spellings"].append({"text": text, "existing": records[key(text)][:], "additional": [gram, territory]})
        records[key(text)].append((gram, territory))
        exact = list(source_matches(index, text, wanted))
        lookup = {(sense, synset): (form, filename, pos) for form, filename, pos, sense, synset in exact}
        pairs = list(zip(senses, synsets, strict=True))
        if label == "oxytocin" and any(pair not in lookup for pair in pairs):
            corrected = []
            for sense, sid in pairs:
                candidates = [pair for pair in lookup if pair[1] == sid and
                              re.sub(r"['-]", "", pair[0]).replace("_", "") ==
                              re.sub(r"['-]", "", sense).replace("_", "")]
                if len(candidates) != 1:
                    break
                corrected.append(candidates[0])
            if len(corrected) == len(pairs):
                new_pairs = list(dict.fromkeys(corrected))
                report["sense_metadata_repairs"].append({"text": text, "supplied": pairs, "canonical": new_pairs})
                pairs = new_pairs
                senses, synsets = map(list, zip(*pairs, strict=True))
        if not pairs or any((sense, synset) not in lookup or synset not in index.synsets or
                            key(text) not in {key(member) for member in index.synsets[synset]["members"]}
                            for sense, synset in pairs):
            report["source_failures"].append({"text": text, "grammar": gram, "pairs": pairs})
            continue
        source_form = lookup[pairs[0]][0]
        if text != source_form and not any(item[0] == text for item in exact):
            report["source_spelling_variants"].append({"text": text, "source_spelling": source_form})
        selected = index.synsets[synsets[0]]
        if lexfile and lexfile != index.domains[synsets[0]]:
            report["domain_failures"].append({"text": text, "supplied": lexfile, "actual": index.domains[synsets[0]]})
        if gloss is not None and (gloss if isinstance(gloss, list) else [gloss]) != selected.get("definition", []):
            if gloss != next(iter(selected.get("definition", [])), None):
                report["gloss_differences"].append({"text": text, "supplied": gloss, "actual": selected.get("definition", [])})
        graph_path = graph_trace(index, territory, seed, relation, hops, synsets) if graph else None
        if graph and graph_path is None:
            report["graph_failures"].append({"text": text, "seed": seed, "relation": relation, "hops": hops})
        elif not graph and seed is not None and key(seed) != key(text):
            report["seed_spelling_differences"].append({"text": text, "seed": seed})
        actual_prons = dictionary.get(key(text), [])
        if [p["arpabet"] for p in original_prons] != [p["arpabet"] for p in actual_prons]:
            report["pronunciation_variant_differences"].append({"text": text, "supplied": [p["arpabet"] for p in original_prons],
                                                                "actual": [p["arpabet"] for p in actual_prons]})
        if original_prons != actual_prons:
            report["phonetic_metadata_differences"].append(text)
        if label in ("perceptual", "associative"):
            initials = list(dict.fromkeys(p["initial_sound"] for p in actual_prons))
            rhymes = list(dict.fromkeys(p["rhyme_key"] for p in actual_prons if p["rhyme_key"]))
            supplied = ((row["phonetics"]["initial_keys"], row["phonetics"]["rhyme_keys"])
                        if label == "perceptual" else (row["initial_phonetic_keys"], row["rhyme_keys"]))
            if supplied != (initials, rhymes):
                report["phonetic_key_array_differences"].append(text)

        normalized = {
            "entry": text, "pos": wanted, "territory": territory,
            "sense_keys": senses, "synset_ids": synsets, "selection": GRAPH if graph else DIRECT,
            "pronunciations": actual_prons, "pronunciation_source": "CMUdict 1.1.3 exact headword" if actual_prons else None,
            "grammatical_category": "noun" if wanted == "n" else "adjective", "lexical_source": SOURCE,
            "source_entry_file": lookup[pairs[0]][1],
        }
        if graph_path:
            normalized["graph_path"] = graph_path
        if label == "perceptual":
            assert row["source_pos"] == wanted or (row["source_pos"] == "s" and wanted == "a")
            assignments[text] = row["perceptual"]["bucket_ids"]
        entries.append(normalized)
        territory_senses[territory][index.domains[synsets[0]]] += 1
        if label == "associative":
            selected_synsets[synsets[0]].append(text)
            all_synsets = list(dict.fromkeys(item[-1] for item in exact))
            for sid in all_synsets:
                all_member_synsets[sid].append(text)
            if len(all_synsets) > 1:
                report["polysemous"].append(text)
            flagged = []
            for sid in all_synsets:
                defs = index.synsets[sid].get("definition", [])
                if any(re.search(r"\b(?:trade\s?mark|trade name|brand name|proprietary name|registered mark)\b", definition, re.I) for definition in defs):
                    flagged.append({"synset": sid, "selected": sid in synsets, "definition": defs})
            if flagged:
                report["trademark_gloss_flags"].append({"text": text, "territory": territory, "senses": flagged})
            if len(all_synsets) >= 8:
                report["high_polysemy"].append({"text": text, "territory": territory, "sense_count": len(all_synsets),
                                                 "selected": selected.get("definition", []), "alternatives": [
                    {"synset": sid, "definition": index.synsets[sid].get("definition", [])} for sid in all_synsets if sid not in synsets
                ]})
    def source_word(row):
        return next(row[field] for field in ("word", "term", "text") if field in row)
    assert [source_word(row) for row in csv_mirror] == [source_word(row) for row in rows], f"{label} CSV spelling or order differs"
    seen_sample = set()
    for row in sample:
        word = source_word(row)
        assert key(word) in records and key(word) not in seen_sample
        seen_sample.add(key(word))
        gram, territory = records[key(word)][0]
        if label == "oxytocin":
            choices = [(g, t) for g, t in records[key(word)] if g == row["pool"] and t == row["category"]]
            if not choices:
                report["sample_metadata_differences"].append({"text": word, "pool": row["pool"], "category": row["category"]})
            else:
                gram, territory = choices[0]
        review.append({"entry": word, "class": gram, "territory": territory,
                       **({"bucket": row["review_bucket"]} if label == "perceptual" else {})})
    phonetic = sum(bool(row["pronunciations"]) for row in entries)
    graph_count = sum(row["selection"] == GRAPH for row in entries)
    counts = {
        "total": len(entries), "categories": {"noun": sum(row["pos"] == "n" for row in entries),
                                             "adjective": sum(row["pos"] == "a" for row in entries)},
        "exact_pronunciation_entries": phonetic, "missing_pronunciation_entries": len(entries)-phonetic,
        "graph_discoveries": graph_count, "editorial_seed_matches": len(entries)-graph_count,
    }
    results = {
        "submitted": len(rows), "unique_spellings": len(records), "counts": counts, "graph_paths_verified": graph_count-len(report["graph_failures"]),
        "entries_with_alternates": sum(len(row["pronunciations"]) > 1 for row in entries),
        "unique_verified_territories": dict(Counter(row["territory"] for row in entries)),
        "territory_lexfiles": territory_senses,
        "licenses": legal_files(bundle, root, pins),
        "package_manifest": archive_checks(bundle, root), "findings": dict(report), "sample": review,
    }
    if label == "associative":
        results["repeated_selected_synsets"] = {sid: words for sid, words in selected_synsets.items() if len(words) > 1}
        results["shared_senses_including_unselected"] = {sid: words for sid, words in all_member_synsets.items() if len(words) > 1}
    if label == "perceptual":
        results["bucket_counts"] = {bucket: len(pool) for bucket, pool in data["bucket_index"].items()}
    return entries, counts, results, assignments, data.get("bucket_index") if isinstance(data, dict) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("wordnet_cache", type=Path)
    parser.add_argument("cmudict_data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    archive = args.downloads / "english-wordnet-2025-edition.zip"
    index = WordNet(archive, args.wordnet_cache)
    assert index.commit == OEWN_COMMIT
    dictionary = read_pronunciations(args.cmudict_data / "cmudict.dict")
    with ZipFile(archive) as wn:
        pins = {label: wn.read(index.root + file) for label, file in WORDNET_FILES.items()}
    pins["cmudict"] = (args.cmudict_data / "LICENSE").read_bytes()
    args.output.mkdir(parents=True, exist_ok=True)
    for label, (filename, root, prompt) in BUNDLES.items():
        package = args.downloads / filename
        with ZipFile(package) as bundle:
            entries, counts, results, assignments, supplied_buckets = audit_bundle(index, dictionary, label, bundle, root, pins)
        results["archive_sha256"] = sha256(package.read_bytes()).hexdigest()
        results["prompt_sha256"] = sha256((args.downloads / prompt).read_bytes()).hexdigest()
        results["wordnet_sha256"] = ARCHIVE_SHA256
        results["cmudict_sha256"] = CMUDICT_SHA256
        write_json(args.output / (label + "-audit.json"), results)
        write_json(args.output / (label + "-normalized.json"), {
            "records": entries, "counts": counts, "assignments": assignments, "supplied_buckets": supplied_buckets,
        })
        if label == "oxytocin":
            with ZipFile(package) as bundle:
                seeds = json.loads(bundle.read(root + "/editorial_search_seeds.json"))["categories"]
            occupied = {key(row["entry"]) for row in entries}
            alternatives = {}
            for duplicate in results["findings"].get("duplicate_spellings", []):
                _, territory = duplicate["additional"]
                candidates = []
                for word in seeds[territory]["modifiers"]:
                    if key(word) in occupied:
                        continue
                    candidate = index.match(word, "a")
                    if candidate:
                        candidates.append({"text": candidate["entry"], "senses": [
                            {"synset": sid, "definition": index.synsets[sid].get("definition", [])}
                            for sid in candidate["synset_ids"]]})
                alternatives[duplicate["text"]] = candidates
            write_json(args.output / "oxytocin-alternatives.json", alternatives)
        print(label, counts, "findings", {name: len(values) for name, values in results["findings"].items()},
              "licenses", results["licenses"]["matches_pinned_notices"], "manifest differences", results["package_manifest"]["mismatches"],
              "verified graph paths", results["graph_paths_verified"], flush=True)


if __name__ == "__main__":
    main()
