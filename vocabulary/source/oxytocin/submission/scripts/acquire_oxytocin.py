#!/usr/bin/env python3
"""Acquire and enrich Paint Fiction's Oxytocin vocabulary from pinned OEWN + CMUdict data.

The script intentionally separates editorial search controls from lexical provenance:
search seeds identify OEWN senses and safe one-hop graph neighborhoods; every emitted
vocabulary entry is an OEWN member. No unsourced vocabulary is added.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import yaml
import cmudict

YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)

def yaml_load_text(text: str):
    return yaml.load(text, Loader=YAML_LOADER)

SCHEMA_VERSION = "paint-fiction-vocabulary-interchange-1"
DIMENSION_VERSION = "1.0.0"
OEWN_VERSION = "2025-edition"
OEWN_COMMIT = "dc343f2683279ecbb13fab4e2fd778d7b162d287"
CMUDICT_VERSION = "1.1.3"
CMUDICT_DICT_SHA256 = "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22"

NOUN_TARGET = 700
MOD_TARGET = 300

CATEGORY_ANCHORS = {
    "childhood_and_discovery": {
        "toy", "play", "game", "child", "childhood", "school", "classroom", "playground",
        "amusement", "recreation", "party", "fair", "camp", "swim", "bicycle", "juvenile",
        "student", "pupil", "birthday", "vacation", "summer", "collection", "discover", "writing", "drawing", "blackboard", "classroom", "crayon", "plaything", "spin", "spinning", "adhesive", "label", "break", "pause"
    },
    "family_and_domestic_life": {
        "home", "household", "family", "kitchen", "furniture", "cooking", "bedding", "textile",
        "room", "appliance", "table", "chair", "cloth", "laundry", "meal", "domestic", "bedroom",
        "living", "grandparent", "relative", "photograph", "vehicle"
    },
    "belonging_and_community": {
        "public", "town", "city", "village", "neighborhood", "community", "shop", "transit", "station",
        "school", "sport", "celebration", "street", "park", "restaurant", "civic", "library", "market",
        "parade", "festival", "local", "municipal", "meeting"
    },
    "affection_and_companionship": {
        "friend", "companion", "affection", "pet", "greeting", "gift", "keepsake", "care", "trust", "love",
        "social", "comfort", "welcome", "visit", "animal", "pet", "domestic", "garment", "reunion", "kindness",
        "hospitality", "conversation", "promise", "meeting", "appointment", "romance", "courtship", "celebration", "mild", "soft", "caring"
    },
    "nostalgia_and_cultural_memory": {
        "old", "former", "obsolete", "historical", "device", "recording", "telephone", "garment", "furniture",
        "craft", "travel", "analog", "household", "traditional", "period", "antique", "vintage", "mechanical",
        "radio", "photograph", "postcard", "typewriter"
    },
    "sensory_experience": {
        "texture", "fabric", "food", "smell", "aroma", "weather", "water", "summer", "laundry", "sound",
        "material", "outdoor", "warm", "cooking", "taste", "tactile", "cloth", "soft", "rain", "sun",
        "beach", "garden", "fresh", "fragrant"
    },
}

# These exclusions are deliberately narrow: they remove graph drift into material that
# conflicts with the brief without sanitizing neutral or mildly awkward vocabulary.
HARD_EXCLUDE_TERMS = {
    "rape", "rapist", "murder", "murderer", "torture", "torturer", "execution", "corpse", "cadaver",
    "suicide", "genocide", "assault", "molestation", "abuse", "abuser", "slavery", "slave", "lynching",
    "pornography", "pornographic", "prostitute", "prostitution", "whore", "slut", "incest", "necrophilia",
    "bestiality", "feces", "faeces", "urine", "vomit", "pus", "gangrene", "tumor", "cancer", "lesion"
}
HARD_EXCLUDE_DEFINITION_TOKENS = {
    "rape", "murder", "torture", "execution", "corpse", "suicide", "genocide", "molestation", "pornographic",
    "incest", "necrophilia", "bestiality", "feces", "faeces", "urine", "vomit", "gangrene"
}
PREDICTABLE_MODIFIERS = {
    "happy", "lovely", "blissful", "precious", "magical", "cherished", "dreamy", "delightful", "perfect", "sweet"
}
EDITORIAL_TERM_EXCLUDE = {
    # Polysemous forms whose available OEWN sense is materially off-brief for this pool.
    ("noun", "mangle"),
    ("modifier", "plush"),
    ("modifier", "together"),
    ("modifier", "cardboard"),
    ("modifier", "corded"),
}
GRAPH_GENERIC_TERMS = {
    "entity", "object", "physical object", "whole", "artifact", "instrumentality", "thing", "something",
    "person", "individual", "someone", "somebody", "state", "condition", "quality", "attribute", "relation",
    "relationship", "activity", "action", "act", "event", "feeling", "emotion", "happiness", "love", "affection",
    "family", "group", "collection", "material", "substance", "location", "place", "area", "structure", "device",
    "food", "clothing", "garment", "furniture", "container", "animal", "plant", "sound", "board", "card", "club", "counter", "cover", "park", "plug", "school", "stand", "camp", "exposure", "associate", "lap covering", "lead", "true cat"
}

NOUN_LEXFILE_BONUS = {
    "noun.artifact": 9.0,
    "noun.food": 8.0,
    "noun.animal": 6.0,
    "noun.person": 4.5,
    "noun.location": 5.0,
    "noun.plant": 5.0,
    "noun.substance": 4.0,
    "noun.event": 3.5,
    "noun.act": 2.0,
    "noun.communication": 2.0,
    "noun.group": 1.0,
    "noun.feeling": -5.0,
    "noun.cognition": -5.0,
    "noun.attribute": -5.0,
    "noun.state": -3.5,
    "noun.quantity": -7.0,
    "noun.relation": -6.0,
}

CATEGORY_NOUN_LEXFILE_BONUS = {
    "childhood_and_discovery": {"noun.artifact": 9, "noun.act": 8, "noun.event": 7, "noun.food": 5, "noun.animal": 5, "noun.communication": 5, "noun.location": 4, "noun.substance": 3},
    "family_and_domestic_life": {"noun.artifact": 10, "noun.food": 7, "noun.person": 7, "noun.communication": 5, "noun.substance": 4, "noun.act": 4, "noun.event": 3},
    "belonging_and_community": {"noun.location": 10, "noun.artifact": 9, "noun.person": 8, "noun.group": 7, "noun.event": 7, "noun.act": 6, "noun.communication": 5},
    "affection_and_companionship": {"noun.person": 10, "noun.animal": 10, "noun.artifact": 8, "noun.group": 7, "noun.event": 7, "noun.act": 7, "noun.communication": 6, "noun.food": 1, "noun.substance": 1},
    "nostalgia_and_cultural_memory": {"noun.artifact": 11, "noun.person": 8, "noun.communication": 7, "noun.act": 6, "noun.event": 5, "noun.location": 4, "noun.food": 3},
    "sensory_experience": {"noun.food": 11, "noun.substance": 10, "noun.artifact": 8, "noun.plant": 7, "noun.event": 6, "noun.animal": 4, "noun.location": 4},
}

SEED_SYNSET_OVERRIDES = {
    ("affection_and_companionship", "bracelet", "noun"): "02891211-n",
    ("affection_and_companionship", "fuzzy", "modifier"): "00215757-s",
    ("affection_and_companionship", "hospitable", "modifier"): "01246699-a",
    ("affection_and_companionship", "note", "noun"): "06638793-n",
    ("affection_and_companionship", "personal", "modifier"): "01771841-a",
    ("affection_and_companionship", "quiet", "modifier"): "01929162-a",
    ("affection_and_companionship", "shy", "modifier"): "00340839-a",
    ("affection_and_companionship", "wink", "noun"): "06891984-n",
    ("belonging_and_community", "hospitable", "modifier"): "01246699-a",
    ("belonging_and_community", "quiet", "modifier"): "01929162-a",
    ("belonging_and_community", "usher", "noun"): "10761478-n",
    ("childhood_and_discovery", "plastic", "noun"): "14616790-n",
    ("family_and_domestic_life", "faded", "modifier"): "00406038-s",
    ("family_and_domestic_life", "floral", "modifier"): "01793214-s",
    ("family_and_domestic_life", "secondhand", "modifier"): "01644709-s",
    ("family_and_domestic_life", "tinny", "modifier"): "01533286-s",
    ("family_and_domestic_life", "warm", "modifier"): "02539669-a",
    ("nostalgia_and_cultural_memory", "cracked", "modifier"): "02247223-s",
    ("nostalgia_and_cultural_memory", "fringed", "modifier"): "00059081-s",
    ("nostalgia_and_cultural_memory", "homespun", "modifier"): "00678181-s",
    ("nostalgia_and_cultural_memory", "painted", "modifier"): "01717826-a",
    ("nostalgia_and_cultural_memory", "patched", "modifier"): "01644583-s",
    ("nostalgia_and_cultural_memory", "scratchy", "modifier"): "00300342-s",
    ("nostalgia_and_cultural_memory", "tattered", "modifier"): "02594057-s",
    ("nostalgia_and_cultural_memory", "threadbare", "modifier"): "02594336-s",
    ("nostalgia_and_cultural_memory", "tufted", "modifier"): "00060553-s",
    ("nostalgia_and_cultural_memory", "faded", "modifier"): "00406038-s",
    ("nostalgia_and_cultural_memory", "floral", "modifier"): "01793214-s",
    ("sensory_experience", "aromatic", "modifier"): "01056127-s",
    ("sensory_experience", "bubbly", "modifier"): "02284054-s",
    ("sensory_experience", "canvas", "noun"): "02957109-n",
    ("sensory_experience", "fuzzy", "modifier"): "00215757-s",
    ("sensory_experience", "sandy", "modifier"): "00143308-a",
    ("sensory_experience", "warm", "modifier"): "02539669-a",
    ("sensory_experience", "woolly", "modifier"): "01157854-s",
    # Editorial sense pins for highly polysemous everyday terms.
    ("affection_and_companionship", "celebration", "noun"): "07465251-n",
    ("affection_and_companionship", "collar", "noun"): "03072490-n",
    ("affection_and_companionship", "gift", "noun"): "13285910-n",
    ("affection_and_companionship", "lap", "noun"): "05570228-n",
    ("affection_and_companionship", "letter", "noun"): "06636668-n",
    ("affection_and_companionship", "pat", "noun"): "00126256-n",
    ("affection_and_companionship", "ring", "noun"): "04099721-n",
    ("affection_and_companionship", "ritual", "noun"): "01029801-n",
    ("affection_and_companionship", "slipper", "noun"): "04248522-n",
    ("affection_and_companionship", "visit", "noun"): "01235721-n",
    ("affection_and_companionship", "awkward", "modifier"): "00482429-s",
    ("affection_and_companionship", "easygoing", "modifier"): "00715469-s",
    ("affection_and_companionship", "kind", "modifier"): "01374976-a",
    ("affection_and_companionship", "loyal", "modifier"): "00962433-s",
    ("belonging_and_community", "picnic", "noun"): "07592003-n",
    ("belonging_and_community", "recital", "noun"): "06906480-n",
    ("belonging_and_community", "temple", "noun"): "04414570-n",
    ("belonging_and_community", "accessible", "modifier"): "00019169-a",
    ("belonging_and_community", "annual", "modifier"): "01976215-s",
    ("belonging_and_community", "central", "modifier"): "00330729-a",
    ("belonging_and_community", "collective", "modifier"): "02119981-s",
    ("belonging_and_community", "cooperative", "modifier"): "00622591-a",
    ("belonging_and_community", "cultural", "modifier"): "02883805-a",
    ("belonging_and_community", "traditional", "modifier"): "00613438-a",
    ("childhood_and_discovery", "locker", "noun"): "02936846-n",
    ("childhood_and_discovery", "paddle", "noun"): "03879094-n",
    ("family_and_domestic_life", "radio", "noun"): "04050813-n",
    ("family_and_domestic_life", "sedan", "noun"): "04173342-n",
    ("family_and_domestic_life", "television", "noun"): "04413042-n",
    ("family_and_domestic_life", "buttery", "modifier"): "00995641-s",
    ("family_and_domestic_life", "muffled", "modifier"): "01457764-s",
    ("family_and_domestic_life", "soapy", "modifier"): "03037833-a",
    ("family_and_domestic_life", "well-worn", "modifier"): "02595048-s",
    ("nostalgia_and_cultural_memory", "blotter", "noun"): "14805911-n",
    ("nostalgia_and_cultural_memory", "turntable", "noun"): "04508845-n",
    ("nostalgia_and_cultural_memory", "manual", "modifier"): "00184143-a",
    ("sensory_experience", "breezy", "modifier"): "00306024-s",
    ("sensory_experience", "frog", "noun"): "01642406-n",
    ("sensory_experience", "grass", "noun"): "12122650-n",
    ("sensory_experience", "kettle", "noun"): "03618023-n",
    ("sensory_experience", "pudding", "noun"): "07628241-n",
    ("sensory_experience", "puddle", "noun"): "09420482-n",
    ("sensory_experience", "shade", "noun"): "14008098-n",
    ("sensory_experience", "sunshine", "noun"): "11505767-n",
    ("sensory_experience", "vanilla", "noun"): "05724409-n",
    ("sensory_experience", "rough", "modifier"): "02246206-a",
    ("sensory_experience", "smooth", "modifier"): "02244586-a",
}

SEED_SENSE_HINTS = {
    ("affection_and_companionship", "trust"): {"confidence", "reliance", "belief", "faith"},
    ("affection_and_companionship", "wave"): {"gesture", "hand", "signal", "greeting"},
    ("affection_and_companionship", "wink"): {"signal", "eye", "gesture"},
    ("affection_and_companionship", "note"): {"message", "written", "writing", "memorandum"},
    ("affection_and_companionship", "leash"): {"rope", "animal", "restrain"},
    ("affection_and_companionship", "bracelet"): {"jewelry", "ornament", "wrist"},
    ("affection_and_companionship", "fuzzy"): {"soft", "hair", "fiber", "texture"},
    ("affection_and_companionship", "paired"): {"pair", "matching", "two", "together"},
    ("belonging_and_community", "program"): {"performance", "event", "booklet", "schedule", "printed"},
    ("belonging_and_community", "fundraiser"): {"event", "money", "raise", "benefit"},
    ("belonging_and_community", "usher"): {"theater", "theatre", "seat", "audience"},
    ("childhood_and_discovery", "sticker"): {"adhesive", "label"},
    ("childhood_and_discovery", "recess"): {"pause", "break", "work", "school"},
    ("childhood_and_discovery", "top"): {"plaything", "spin", "spinning", "child"},
    ("childhood_and_discovery", "sandy"): {"sand", "covered"},
    ("family_and_domestic_life", "faded"): {"color", "colour", "brightness", "freshness"},
    ("family_and_domestic_life", "floral"): {"pattern", "design", "flower"},
    ("family_and_domestic_life", "secondhand"): {"used", "previous", "owned"},
    ("family_and_domestic_life", "tinny"): {"sound", "metallic", "thin"},
    ("family_and_domestic_life", "warm"): {"temperature", "heat", "moderately", "comfortable"},
    ("sensory_experience", "aromatic"): {"fragrant", "odor", "odour", "smell"},
    ("sensory_experience", "bubbly"): {"bubble", "bubbles", "effervescent", "gas"},
    ("sensory_experience", "canvas"): {"fabric", "cloth", "material"},
    ("sensory_experience", "coffee"): {"beverage", "drink", "brewed"},
    ("sensory_experience", "jam"): {"fruit", "preserve", "jellied"},
    ("sensory_experience", "juicy"): {"juice", "succulent", "moist"},
    ("sensory_experience", "leaf"): {"plant", "foliage", "tree"},
    ("sensory_experience", "rattan"): {"palm", "stem", "cane", "material"},
    ("sensory_experience", "sandy"): {"sand", "covered"},
    ("sensory_experience", "toast"): {"bread", "browned", "slice"},
    ("sensory_experience", "warm"): {"temperature", "heat", "moderately", "comfortable"},
    ("sensory_experience", "woolly"): {"wool", "fiber", "hair", "texture"},
    ("nostalgia_and_cultural_memory", "tufted"): {"tuft", "upholstery", "fabric", "furniture"},
}

EDITORIAL_GRAPH_EXCLUDE = {
    "embracement", "neglige", "paraquet", "dandle board", "pinwheel wind collector",
    "couthie", "localist", "right-hand", "sealed", "garden", "comprehensive", "childly",
    "screaky", "unlifelike", "attenuate", "flea-bitten", "insincere", "crested",
    "one-eared", "powered", "muzzy", "flag-waving", "corporate trust", "opposite",
    "gay", "lap covering", "true cat", "scarf joint",
    "ad hominem", "adjuvant", "arenaceous", "assistive", "attending", "bantam",
    "box kodak", "carrier", "case", "common", "divided up", "eared", "ex post facto",
    "hand-down", "made-up", "mated", "played out", "pure", "quiescent", "shared out",
    "stop", "tatterdemalion", "usual", "worm-eaten", "jubilation", "corded",
    "barbeque", "benign", "benignant", "bowtie", "cabinet", "chess board", "cooky jar",
    "crocheting", "embracing", "facilitative", "facilitatory", "gracious", "implemental",
    "instrumental", "laborsaving", "laboursaving", "large-hearted", "line", "live", "ministrant",
    "post card", "reformative", "retroactive", "saponaceous", "screen", "soda jerker", "knit",
    "corporate", "conventicle", "diaphragm", "hebdomadal", "hebdomadary", "photographic camera",
    "reformatory", "stabilising", "stabilizing", "steadying", "subservient"
}

RELATION_SCORE = {
    "direct_seed": 100.0,
    "synonym": 73.0,
    "hyponym": 62.0,
    "mero_part": 61.0,
    "mero_member": 59.0,
    "mero_substance": 56.0,
    "similar": 61.0,
    "also": 54.0,
    "hypernym": 43.0,
    "holo_part": 46.0,
    "holo_member": 45.0,
    "holo_substance": 44.0,
}

SAFE_FORWARD_NOUN = {"hypernym", "mero_part", "mero_member", "mero_substance"}
SAFE_FORWARD_ADJ = {"similar", "also"}
SAFE_INVERSE = {
    "hypernym": "hyponym",
    "mero_part": "holo_part",
    "mero_member": "holo_member",
    "mero_substance": "holo_substance",
}

WORD_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")
TERM_ALLOWED_RE = re.compile(r"^[A-Za-z][A-Za-z' -]*[A-Za-z]$|^[A-Za-z]$")


def norm_text(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("_", " ").strip()).lower()


def match_key(s: str) -> str:
    return re.sub(r"[-\s]+", " ", norm_text(s))


def tokens(s: str) -> set[str]:
    return set(WORD_RE.findall(norm_text(s)))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class Synset:
    sid: str
    pos: str
    lexfile: str
    members: list[str]
    definitions: list[str]
    relations: dict[str, list[str]]

    @property
    def definition(self) -> str:
        return " ".join(self.definitions)


@dataclass
class Hit:
    term: str
    synset_id: str
    pos: str
    lexfile: str
    definition: str
    category: str
    seed: str
    method: str
    relation: str
    score: float
    seed_index: int


@dataclass
class Candidate:
    key: str
    term: str
    pool: str
    best: Hit
    hits: list[Hit] = field(default_factory=list)

    def add(self, hit: Hit) -> None:
        self.hits.append(hit)
        if (hit.score, -hit.seed_index, hit.synset_id) > (self.best.score, -self.best.seed_index, self.best.synset_id):
            self.best = hit

    @property
    def score(self) -> float:
        categories = {h.category for h in self.hits}
        seeds = {h.seed for h in self.hits}
        return self.best.score + min(8.0, 1.5 * (len(seeds) - 1)) + min(4.0, 1.0 * (len(categories) - 1))


def load_synsets(oewn_dir: Path) -> tuple[dict[str, Synset], dict[str, list[str]]]:
    yaml_dir = oewn_dir / "src" / "yaml"
    synsets: dict[str, Synset] = {}
    lemma_to_synsets: dict[str, list[str]] = defaultdict(list)
    for p in sorted(yaml_dir.glob("noun.*.yaml")) + sorted(yaml_dir.glob("adj.*.yaml")):
        raw = yaml_load_text(p.read_text(encoding="utf-8")) or {}
        lexfile = p.stem
        for sid, rec in raw.items():
            pos = rec.get("partOfSpeech", "")
            if pos not in {"n", "a", "s"}:
                continue
            members = [str(m) for m in rec.get("members", [])]
            definitions = [str(d) for d in rec.get("definition", [])]
            rels: dict[str, list[str]] = {}
            for k, v in rec.items():
                if k in {"members", "definition", "example", "ili", "partOfSpeech", "wikidata", "source"}:
                    continue
                if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
                    rels[k] = list(v)
            synsets[sid] = Synset(sid, pos, lexfile, members, definitions, rels)
            for m in members:
                lemma_to_synsets[match_key(m)].append(sid)
    return synsets, lemma_to_synsets


def build_inverse(synsets: dict[str, Synset]) -> dict[str, list[tuple[str, str]]]:
    inverse: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for sid, syn in synsets.items():
        for rel, inv_rel in SAFE_INVERSE.items():
            for target in syn.relations.get(rel, []):
                if target in synsets:
                    inverse[target].append((sid, inv_rel))
    return inverse


def sense_relevance(syn: Synset, category: str) -> float:
    anchor = CATEGORY_ANCHORS[category]
    context = tokens(syn.definition + " " + " ".join(syn.members))
    overlap = len(anchor & context)
    return min(10.0, overlap * 2.0)


def term_quality(term: str, pool: str, lexfile: str, method: str) -> float:
    t = norm_text(term)
    words = t.split()
    score = 0.0
    if 2 <= len(t) <= 18:
        score += 2.5
    elif len(t) > 28:
        score -= 4.0
    if 2 <= len(words) <= 3:
        score += 3.0
    elif len(words) >= 4:
        score -= 2.0
    if "-" in t:
        score += 0.5
    if pool == "noun":
        score += NOUN_LEXFILE_BONUS.get(lexfile, 0.0)
    if method != "direct_seed" and t in GRAPH_GENERIC_TERMS:
        score -= 50.0
    return score


def acceptable_term(term: str, pool: str, definition: str, method: str) -> bool:
    t = norm_text(term)
    if not t or len(t) > 38 or len(t.split()) > 4:
        return False
    if not TERM_ALLOWED_RE.match(term):
        return False
    if any(ch.isdigit() for ch in term):
        return False
    if term.isupper() and len(term) > 1:
        return False
    if method != "direct_seed" and term[:1].isupper():
        return False
    if method != "direct_seed" and t in EDITORIAL_GRAPH_EXCLUDE:
        return False
    term_tokens = tokens(t)
    if term_tokens & HARD_EXCLUDE_TERMS:
        return False
    def_tokens = tokens(definition)
    if def_tokens & HARD_EXCLUDE_DEFINITION_TOKENS:
        return False
    if (pool, t) in EDITORIAL_TERM_EXCLUDE:
        return False
    if pool == "modifier" and t in PREDICTABLE_MODIFIERS:
        return False
    if method != "direct_seed" and t in GRAPH_GENERIC_TERMS:
        return False
    return True


def make_hit(syn: Synset, term: str, category: str, seed: str, method: str, relation: str, seed_index: int) -> Hit | None:
    pool = "noun" if syn.pos == "n" else "modifier"
    if not acceptable_term(term, pool, syn.definition, method):
        return None
    base = RELATION_SCORE[relation]
    score = base + sense_relevance(syn, category) + term_quality(term, pool, syn.lexfile, method)
    # Earlier editorial seeds are weakly preferred, without overwhelming lexical evidence.
    score += max(0.0, 4.0 - seed_index * 0.012)
    return Hit(term, syn.sid, syn.pos, syn.lexfile, syn.definition, category, seed, method, relation, score, seed_index)


def seed_sense_score(
    syn: Synset,
    category: str,
    category_seed_keys: set[str],
    category_context_tokens: set[str],
    seed: str,
) -> float:
    """Rank an ambiguous editorial seed's OEWN senses before graph expansion."""
    context = tokens(syn.definition + " " + " ".join(syn.members)) - tokens(seed)
    anchor_overlap = len(CATEGORY_ANCHORS[category] & context)
    seed_context_overlap = len(category_context_tokens & context)
    hint_overlap = len(SEED_SENSE_HINTS.get((category, norm_text(seed)), set()) & context)
    score = anchor_overlap * 6.0 + seed_context_overlap * 1.75 + hint_overlap * 14.0
    if syn.pos == "n":
        score += CATEGORY_NOUN_LEXFILE_BONUS.get(category, {}).get(syn.lexfile, 0.0)
    # Strong evidence: a synonym is itself another seed in the same editorial territory.
    score += 8.0 * sum(1 for m in syn.members if match_key(m) in category_seed_keys and match_key(m) != match_key(seed))
    # Small specificity preference prevents ties from drifting to large polysemous synonym sets.
    score -= max(0, len(syn.members) - 1) * 0.15
    return score



def collect_candidates(seeds: dict[str, Any], synsets: dict[str, Synset], lemma_to_synsets: dict[str, list[str]], inverse: dict[str, list[tuple[str, str]]]) -> dict[str, Candidate]:
    candidates: dict[str, Candidate] = {}
    seed_counter = 0
    category_seed_keys = {
        cat: {match_key(x) for group in (payload.get("nouns", []), payload.get("modifiers", [])) for x in group}
        for cat, payload in seeds["categories"].items()
    }
    category_context_tokens = {
        cat: set().union(*(tokens(x) for group in (payload.get("nouns", []), payload.get("modifiers", [])) for x in group))
        for cat, payload in seeds["categories"].items()
    }
    for category, payload in seeds["categories"].items():
        for pool_key in ("nouns", "modifiers"):
            desired_pool = "noun" if pool_key == "nouns" else "modifier"
            for seed in payload.get(pool_key, []):
                seed_counter += 1
                seed_match = match_key(seed)
                direct_sids = []
                for sid in lemma_to_synsets.get(seed_match, []):
                    syn = synsets[sid]
                    syn_pool = "noun" if syn.pos == "n" else "modifier"
                    if syn_pool == desired_pool:
                        direct_sids.append(sid)
                if not direct_sids:
                    continue
                # Expand only the single context-best sense of an ambiguous seed. This prevents
                # polysemous drift such as CAT -> khat tea or DOG -> sausage.
                override_sid = SEED_SYNSET_OVERRIDES.get((category, norm_text(seed), desired_pool))
                if override_sid in direct_sids:
                    sid = override_sid
                else:
                    sid = max(
                        direct_sids,
                        key=lambda x: (seed_sense_score(synsets[x], category, category_seed_keys[category], category_context_tokens[category], seed), x),
                    )
                syn = synsets[sid]
                exact_member = next((m for m in syn.members if match_key(m) == seed_match), seed)
                hit = make_hit(syn, exact_member, category, seed, "direct_seed", "direct_seed", seed_counter)
                if hit:
                    add_candidate(candidates, hit, desired_pool)
                # Synonyms in the same context-selected synset are graph discoveries.
                for m in syn.members:
                    if match_key(m) == seed_match:
                        continue
                    if len(norm_text(seed).split()) > 1 and norm_text(m) in norm_text(seed).split():
                        continue
                    h = make_hit(syn, m, category, seed, "graph", "synonym", seed_counter)
                    if h:
                        add_candidate(candidates, h, desired_pool)
                # Forward safe relations.
                safe_forward = SAFE_FORWARD_NOUN if syn.pos == "n" else SAFE_FORWARD_ADJ
                for rel in safe_forward:
                    for target in syn.relations.get(rel, []):
                        ts = synsets.get(target)
                        if not ts:
                            continue
                        target_pool = "noun" if ts.pos == "n" else "modifier"
                        if target_pool != desired_pool:
                            continue
                        for m in ts.members:
                            h = make_hit(ts, m, category, seed, "graph", rel, seed_counter)
                            if h:
                                add_candidate(candidates, h, desired_pool)
                # Inverse safe relations, chiefly noun hyponyms and holonyms.
                if syn.pos == "n":
                    for source_sid, inv_rel in inverse.get(sid, []):
                        ss = synsets[source_sid]
                        for m in ss.members:
                            h = make_hit(ss, m, category, seed, "graph", inv_rel, seed_counter)
                            if h:
                                add_candidate(candidates, h, desired_pool)
    return candidates


def add_candidate(candidates: dict[str, Candidate], hit: Hit, pool: str) -> None:
    key = match_key(hit.term)
    # Do not let noun/modifier homographs collapse into one another.
    ck = f"{pool}:{key}"
    if ck not in candidates:
        candidates[ck] = Candidate(ck, hit.term, pool, hit, [hit])
    else:
        candidates[ck].add(hit)


def category_quota(total: int, categories: list[str]) -> dict[str, int]:
    base, rem = divmod(total, len(categories))
    return {cat: base + (1 if i < rem else 0) for i, cat in enumerate(categories)}


def select_balanced(candidates: dict[str, Candidate], pool: str, target: int, categories: list[str]) -> list[Candidate]:
    pool_candidates = [c for c in candidates.values() if c.pool == pool]
    grouped: dict[str, list[Candidate]] = defaultdict(list)
    for c in pool_candidates:
        grouped[c.best.category].append(c)
    for arr in grouped.values():
        arr.sort(key=lambda c: (-c.score, c.best.seed_index, norm_text(c.term), c.best.synset_id))
    quotas = category_quota(target, categories)
    selected: list[Candidate] = []
    selected_keys: set[str] = set()
    synset_counts: Counter[str] = Counter()

    def can_take(c: Candidate) -> bool:
        if c.key in selected_keys:
            return False
        # One editorial seed plus at most one close lexical sibling from the same sense.
        # This preserves conceptual breadth and prevents synonym clusters from crowding out territories.
        if synset_counts[c.best.synset_id] >= 2:
            return False
        return True

    for cat in categories:
        taken = 0
        for c in grouped[cat]:
            if not can_take(c):
                continue
            selected.append(c); selected_keys.add(c.key); synset_counts[c.best.synset_id] += 1; taken += 1
            if taken == quotas[cat]:
                break
    if len(selected) < target:
        remainder = sorted(pool_candidates, key=lambda c: (-c.score, c.best.seed_index, norm_text(c.term), c.best.synset_id))
        for c in remainder:
            if not can_take(c):
                continue
            selected.append(c); selected_keys.add(c.key); synset_counts[c.best.synset_id] += 1
            if len(selected) == target:
                break
    if len(selected) != target:
        raise RuntimeError(f"Insufficient {pool} candidates: selected {len(selected)} of target {target}")
    return selected



def load_sense_keys(oewn_dir: Path, selected_synset_terms: set[tuple[str, str]]) -> dict[tuple[str, str], list[str]]:
    """Extract sense keys with a streaming parser over the stable OEWN entries YAML.

    Parsing the entire 23 MB entries corpus into Python objects is unnecessary for a
    1,000-entry selection. The source format is indentation-stable, so we stream top-level
    lemma blocks and capture only id/synset pairs for requested lemma+synset combinations.
    """
    import ast
    wanted = {(sid, match_key(term)) for sid, term in selected_synset_terms}
    wanted_lemmas = {mk for _, mk in wanted}
    out: dict[tuple[str, str], list[str]] = defaultdict(list)
    yaml_dir = oewn_dir / "src" / "yaml"
    current_lemma: str | None = None
    current_id: str | None = None
    interested = False
    for p in sorted(yaml_dir.glob("entries-*.yaml")):
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                if line and not line[0].isspace() and line.rstrip().endswith(":"):
                    raw = line.rstrip()[:-1]
                    try:
                        lemma = ast.literal_eval(raw) if raw[:1] in {"\'", "\""} else raw
                    except Exception:
                        lemma = raw.strip("\'\"")
                    current_lemma = match_key(str(lemma))
                    interested = current_lemma in wanted_lemmas
                    current_id = None
                    continue
                if not interested:
                    continue
                stripped = line.strip()
                if stripped.startswith("- id:") or stripped.startswith("id:"):
                    raw_id = stripped.split(":", 1)[1].strip()
                    try:
                        current_id = ast.literal_eval(raw_id) if raw_id[:1] in {"\'", "\""} else raw_id
                    except Exception:
                        current_id = raw_id.strip("\'\"")
                elif stripped.startswith("synset:") and current_id:
                    sid = stripped.split(":", 1)[1].strip()
                    key = (sid, current_lemma)
                    if key in wanted and current_id not in out[key]:
                        out[key].append(current_id)
                    current_id = None
    return out

def cmu_lookup() -> dict[str, list[list[str]]]:
    if importlib.metadata.version("cmudict") != CMUDICT_VERSION:
        raise RuntimeError(f"cmudict version mismatch: expected {CMUDICT_VERSION}")
    actual_hash = sha256_text(cmudict.dict_string())
    if actual_hash != CMUDICT_DICT_SHA256:
        raise RuntimeError(f"cmudict data hash mismatch: {actual_hash}")
    return cmudict.dict()


def pronunciation_record(phones: list[str]) -> dict[str, Any]:
    initial = re.sub(r"\d", "", phones[0]) if phones else None
    stressed = [i for i, p in enumerate(phones) if re.search(r"[12]$", p)]
    vowelish = [i for i, p in enumerate(phones) if re.search(r"\d$", p)]
    idx = stressed[-1] if stressed else (vowelish[-1] if vowelish else None)
    rhyme = " ".join(phones[idx:]) if idx is not None else None
    syllables = sum(1 for p in phones if re.search(r"\d$", p))
    return {
        "arpabet": " ".join(phones),
        "initial": initial,
        "rhyme_key": rhyme,
        "syllable_count": syllables,
    }


def enrich_phonetics(term: str, cmu: dict[str, list[list[str]]]) -> dict[str, Any]:
    key = norm_text(term)
    pronunciations = cmu.get(key, [])
    records = [pronunciation_record(p) for p in pronunciations]
    return {
        "available": bool(records),
        "match_type": "exact_entry" if records else None,
        "primary": records[0] if records else None,
        "alternatives": records[1:] if len(records) > 1 else [],
    }


def candidate_to_entry(c: Candidate, senses: dict[tuple[str, str], list[str]], cmu: dict[str, list[list[str]]]) -> dict[str, Any]:
    b = c.best
    all_categories = sorted({h.category for h in c.hits})
    all_seeds = sorted({h.seed for h in c.hits})
    sense_keys = senses.get((b.synset_id, match_key(c.term)), [])
    return {
        "term": c.term,
        "pos": "noun" if c.pool == "noun" else "modifier",
        "source": {
            "dataset": "Open English WordNet",
            "version": OEWN_VERSION,
            "synset_id": b.synset_id,
            "sense_keys": sense_keys,
            "lexfile": b.lexfile,
            "definition": b.definition,
        },
        "discovery": {
            "method": b.method,
            "category": b.category,
            "seed": b.seed,
            "relation": b.relation,
            "supporting_categories": all_categories,
            "supporting_seeds": all_seeds,
            "score": round(c.score, 3),
        },
        "phonetics": enrich_phonetics(c.term, cmu),
    }


def flatten_entry(e: dict[str, Any]) -> dict[str, Any]:
    p = e["phonetics"]
    primary = p["primary"] or {}
    alternatives = p["alternatives"]
    return {
        "term": e["term"],
        "pool": e["pos"],
        "category": e["discovery"]["category"],
        "discovery_method": e["discovery"]["method"],
        "seed": e["discovery"]["seed"],
        "relation": e["discovery"]["relation"],
        "synset_id": e["source"]["synset_id"],
        "sense_keys": " | ".join(e["source"]["sense_keys"]),
        "lexfile": e["source"]["lexfile"],
        "definition": e["source"]["definition"],
        "pronunciation_available": p["available"],
        "arpabet": primary.get("arpabet", ""),
        "initial": primary.get("initial", ""),
        "rhyme_key": primary.get("rhyme_key", ""),
        "syllable_count": primary.get("syllable_count", ""),
        "alternative_pronunciations": " || ".join(x["arpabet"] for x in alternatives),
    }


def write_csv(path: Path, entries: list[dict[str, Any]]) -> None:
    rows = [flatten_entry(e) for e in entries]
    fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def measured_counts(nouns: list[dict[str, Any]], modifiers: list[dict[str, Any]]) -> dict[str, Any]:
    all_entries = nouns + modifiers
    methods = Counter(e["discovery"]["method"] for e in all_entries)
    relations = Counter(e["discovery"]["relation"] for e in all_entries)
    categories = Counter(e["discovery"]["category"] for e in all_entries)
    phon = Counter("available" if e["phonetics"]["available"] else "missing" for e in all_entries)
    noun_phon = sum(1 for e in nouns if e["phonetics"]["available"])
    mod_phon = sum(1 for e in modifiers if e["phonetics"]["available"])
    multiword = sum(1 for e in all_entries if " " in e["term"])
    return {
        "total": len(all_entries),
        "nouns": len(nouns),
        "modifiers": len(modifiers),
        "unique_terms_within_pool": len({(e["pos"], match_key(e["term"])) for e in all_entries}),
        "ai_generated_vocabulary_additions": 0,
        "discovery": {
            "direct_seed_matching": methods["direct_seed"],
            "lexical_graph_exploration": methods["graph"],
            "direct_seed_percentage": round(methods["direct_seed"] / len(all_entries) * 100, 2),
            "lexical_graph_percentage": round(methods["graph"] / len(all_entries) * 100, 2),
            "relations": dict(sorted(relations.items())),
        },
        "phonetics": {
            "exact_cmudict_entries": phon["available"],
            "missing_cmudict_entries": phon["missing"],
            "coverage_percentage": round(phon["available"] / len(all_entries) * 100, 2),
            "noun_coverage_percentage": round(noun_phon / len(nouns) * 100, 2),
            "modifier_coverage_percentage": round(mod_phon / len(modifiers) * 100, 2),
            "synthesized_pronunciations": 0,
        },
        "form": {
            "multiword_entries": multiword,
            "multiword_percentage": round(multiword / len(all_entries) * 100, 2),
        },
        "categories": dict(sorted(categories.items())),
    }


def editorial_sample(entries: list[dict[str, Any]], count: int = 50) -> list[dict[str, Any]]:
    # Balanced across pool/category and intentionally includes both direct and graph discoveries.
    buckets: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for e in entries:
        buckets[(e["pos"], e["discovery"]["category"], e["discovery"]["method"])].append(e)
    for arr in buckets.values():
        arr.sort(key=lambda e: (-e["discovery"]["score"], norm_text(e["term"])))
    sample: list[dict[str, Any]] = []
    categories = list(CATEGORY_ANCHORS)
    # 24 nouns + 24 modifiers, evenly distributed, then two highest-scoring unused entries.
    for pool in ("noun", "modifier"):
        for cat in categories:
            direct = buckets.get((pool, cat, "direct_seed"), [])
            graph = buckets.get((pool, cat, "graph"), [])
            for arr in (direct, graph):
                for e in arr[:2]:
                    if e not in sample:
                        sample.append(e)
    if len(sample) < count:
        used = {(e["pos"], match_key(e["term"])) for e in sample}
        ranked = sorted(entries, key=lambda e: (-e["discovery"]["score"], e["pos"], norm_text(e["term"])))
        for e in ranked:
            k = (e["pos"], match_key(e["term"]))
            if k in used:
                continue
            sample.append(e)
            used.add(k)
            if len(sample) == count:
                break
    return sample[:count]


def write_editorial_sample(path: Path, entries: list[dict[str, Any]]) -> None:
    sample = editorial_sample(entries)
    rows = []
    for e in sample:
        r = flatten_entry(e)
        if e["discovery"]["method"] == "direct_seed":
            note = "Exact OEWN lexical entry matched an editorial search seed."
        else:
            note = f"One-hop OEWN graph discovery via {e['discovery']['relation']} from seed '{e['discovery']['seed']}'."
        r["editorial_note"] = note
        rows.append(r)
    fields = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--oewn-dir", required=True, type=Path, help="Extracted english-wordnet-2025-edition directory")
    ap.add_argument("--seeds", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    args = ap.parse_args()

    if not (args.oewn_dir / "src" / "yaml").exists():
        raise SystemExit(f"OEWN YAML directory not found: {args.oewn_dir}")
    seeds = json.loads(args.seeds.read_text(encoding="utf-8"))
    categories = list(seeds["categories"].keys())
    synsets, lemma_to_synsets = load_synsets(args.oewn_dir)
    inverse = build_inverse(synsets)
    candidates = collect_candidates(seeds, synsets, lemma_to_synsets, inverse)
    selected_nouns = select_balanced(candidates, "noun", NOUN_TARGET, categories)
    selected_mods = select_balanced(candidates, "modifier", MOD_TARGET, categories)

    selected_pairs = {(c.best.synset_id, c.term) for c in selected_nouns + selected_mods}
    senses = load_sense_keys(args.oewn_dir, selected_pairs)
    cmu = cmu_lookup()
    nouns = [candidate_to_entry(c, senses, cmu) for c in selected_nouns]
    modifiers = [candidate_to_entry(c, senses, cmu) for c in selected_mods]
    # Deterministic output ordering by category, then term. Category balance remains measured in counts.
    nouns.sort(key=lambda e: (e["discovery"]["category"], norm_text(e["term"])))
    modifiers.sort(key=lambda e: (e["discovery"]["category"], norm_text(e["term"])))
    counts = measured_counts(nouns, modifiers)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "dimension": "oxytocin",
        "dimension_version": DIMENSION_VERSION,
        "creative_note": "Oxytocin is a metaphorical creative dimension, not a scientific claim concerning hormonal responses.",
        "sources": {
            "open_english_wordnet": {
                "version": OEWN_VERSION,
                "commit": OEWN_COMMIT,
                "url": "https://github.com/globalwordnet/english-wordnet",
            },
            "cmudict": {
                "version": CMUDICT_VERSION,
                "data_sha256": CMUDICT_DICT_SHA256,
                "url": "https://github.com/cmusphinx/cmudict",
                "wrapper": "https://pypi.org/project/cmudict/1.1.3/",
            },
        },
        "counts": counts,
        "nouns": nouns,
        "modifiers": modifiers,
    }
    (args.out_dir / "oxytocin_vocabulary.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_csv(args.out_dir / "oxytocin_vocabulary.csv", nouns + modifiers)
    write_editorial_sample(args.out_dir / "editorial_sample_50.csv", nouns + modifiers)
    (args.out_dir / "counts.json").write_text(json.dumps(counts, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Candidate diagnostics make the acquisition auditable without changing the required interchange.
    diag = {
        "candidate_pool_total": len(candidates),
        "noun_candidates": sum(1 for c in candidates.values() if c.pool == "noun"),
        "modifier_candidates": sum(1 for c in candidates.values() if c.pool == "modifier"),
        "selected_nouns": len(nouns),
        "selected_modifiers": len(modifiers),
    }
    (args.out_dir / "acquisition_diagnostics.json").write_text(json.dumps(diag, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"counts": counts, "diagnostics": diag}, indent=2))


if __name__ == "__main__":
    main()
