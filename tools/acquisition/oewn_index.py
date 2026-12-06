"""In-memory lookup and one-hop traversal for the pinned OEWN source ZIP."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import gzip
import json
import re

from yaml import CSafeLoader, load

ARCHIVE_SHA256 = "09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd"
RELATIONS = (
    "hyponym", "hypernym", "mero_part", "mero_member", "mero_substance",
    "holo_part", "holo_member", "holo_substance", "similar", "also",
    "attribute", "pertainym",
)


class WordNet:
    def __init__(self, archive, cache=None):
        self.lemmas = defaultdict(list)
        self.synsets = {}
        self.domains = {}
        self.entry_count = 0
        self.root = "english-wordnet-2025-edition/"
        if sha256(Path(archive).read_bytes()).hexdigest() != ARCHIVE_SHA256:
            raise ValueError("OEWN source archive does not match the pinned fingerprint")
        with ZipFile(archive) as source:
            self.commit = source.comment.decode("ascii").strip()
            if cache is not None and Path(cache).is_file():
                with gzip.open(cache, "rt", encoding="utf-8") as stream:
                    data = json.load(stream)
                if (data["schema"], data["archive_sha256"]) != (1, ARCHIVE_SHA256):
                    raise ValueError("Cache does not match the pinned OEWN archive and index schema")
                self.lemmas.update(data["lemmas"])
                self.synsets = data["synsets"]
                self.domains = data["domains"]
                self.entry_count = data["entry_count"]
                return
            for member in sorted(source.namelist()):
                if not member.startswith(self.root + "src/yaml/"):
                    continue
                name = Path(member).name
                if re.fullmatch(r"entries-.*\.yaml", name):
                    data = load(source.read(member), Loader=CSafeLoader)
                    self.entry_count += len(data)
                    for lemma, parts in data.items():
                        self.lemmas[lemma.casefold()].append((lemma, parts, name))
                elif re.fullmatch(r"(?:noun|adj|adv|verb)\..*\.yaml", name):
                    data = load(source.read(member), Loader=CSafeLoader)
                    self.synsets.update(data)
                    self.domains.update(dict.fromkeys(data, Path(name).stem))
        if cache is not None:
            with gzip.open(cache, "xt", compresslevel=1, encoding="utf-8") as stream:
                json.dump({
                    "schema": 1, "archive_sha256": ARCHIVE_SHA256, "entry_count": self.entry_count,
                    "lemmas": self.lemmas, "synsets": self.synsets, "domains": self.domains,
                }, stream, ensure_ascii=False, separators=(",", ":"))

    def match(self, word, wanted, target=None):
        matches = sorted(self.lemmas.get(word.casefold(), ()), key=lambda item: item[0] != word)
        for lemma, parts, filename in matches:
            source_pos = "n" if wanted == "n" else "[as]"
            source_keys = [key for key in parts if re.fullmatch(source_pos + r"(?:-[0-9]+)?", key)]
            senses = [sense for key in source_keys for sense in parts[key].get("sense", [])]
            if not senses or (target and not any(sense["synset"] == target for sense in senses)):
                continue
            if not all(lemma.casefold() in {member.casefold() for member in self.synsets.get(sense["synset"], {}).get("members", [])} for sense in senses):
                continue
            pos = "a" if any(key.startswith("a") for key in source_keys) else source_keys[0][0]
            return {
                "entry": lemma, "pos": pos, "source_entry_file": filename,
                "source_pos_keys": source_keys,
                "sense_keys": [sense["id"] for sense in senses],
                "synset_ids": [sense["synset"] for sense in senses],
            }
        return None

    def neighbors(self, record):
        for seed_id in dict.fromkeys(record["synset_ids"]):
            seed = self.synsets[seed_id]
            yield from self._members(seed_id, "synonym", seed_id)
            for relation in RELATIONS:
                for target_id in seed.get(relation, []):
                    if isinstance(target_id, str) and target_id in self.synsets:
                        yield from self._members(seed_id, relation, target_id)

    def _members(self, seed_id, relation, target_id):
        for lemma in self.synsets[target_id]["members"]:
            yield lemma, seed_id, relation, target_id
