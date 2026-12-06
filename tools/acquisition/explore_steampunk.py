from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
from zipfile import ZipFile
import ast
import csv
import json
import sys

from oewn_index import WordNet

archive, provisional, out = map(Path, sys.argv[1:])
start = perf_counter()
index = WordNet(archive, out.parent / "oewn-2025-index-v1.json.gz")
print("indexed", index.entry_count, len(index.lemmas), len(index.synsets), index.commit, round(perf_counter() - start, 2), flush=True)
with ZipFile(provisional) as source:
    records = json.loads(source.read("steampunk_vocabulary.json"))
    tree = ast.parse(source.read("build_provisional.py"))
    pools = {name.id: ast.literal_eval(stmt.value) for stmt in tree.body if isinstance(stmt, ast.Assign)
             for name in stmt.targets if isinstance(name, ast.Name) and name.id in ("noun_text", "adj_text")}
verified = {}
missing = defaultdict(list)
for row in records:
    match = index.match(row["entry"], row["pos"])
    if match:
        verified[match["entry"].casefold()] = match | {"territory": row["territory"], "wanted": row["pos"]}
    else:
        missing[row["territory"]].append(row["entry"])
print("missing", json.dumps(missing), flush=True)
direct = defaultdict(list)
graph = defaultdict(lambda: defaultdict(list))
for name, pool in pools.items():
    wanted = "n" if name == "noun_text" else "a"
    for territory, words in pool.items():
        for spelling in words.splitlines():
            spelling = spelling.strip()
            if not spelling:
                continue
            match = index.match(spelling, wanted)
            if match and match["entry"].casefold() not in verified:
                direct[territory].append(match["entry"])
        print("direct", territory, ", ".join(dict.fromkeys(direct[territory])), flush=True)
seen = {row["entry"].casefold() for row in records}
for seed in verified.values():
    for lemma, seed_id, relation, target_id in index.neighbors(seed):
        key = lemma.casefold()
        if key in seen:
            continue
        match = index.match(lemma, seed["wanted"], target_id)
        if match:
            graph[seed["territory"]][match["entry"]].append({
                "seed": seed["entry"], "seed_synset": seed_id, "relation": relation, "target_synset": target_id,
                "target_domain": index.domains[target_id], "definition": index.synsets[target_id].get("definition", []),
            })
print("graph sizes", {territory: len(items) for territory, items in graph.items()}, flush=True)
out.mkdir(exist_ok=True)
(out / "graph.json").write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
(out / "direct.json").write_text(json.dumps(direct, ensure_ascii=False), encoding="utf-8")
(out / "verified.json").write_text(json.dumps(verified, ensure_ascii=False), encoding="utf-8")
(out / "missing.json").write_text(json.dumps(missing, ensure_ascii=False), encoding="utf-8")
