#!/usr/bin/env python3
"""One-hop OEWN lexical graph explorer for editorial seeds.

Reads the source ZIP directly. It traverses synonym membership plus selected synset
relations and emits source-derived candidate spellings. Editorial acceptance is separate.
"""
from __future__ import annotations
import csv, pathlib, sys, zipfile, yaml
RELATIONS={'hypernym','hyponym','mero_part','mero_member','mero_substance','holo_part','holo_member','holo_substance','similar','also','attribute'}

def read_yaml_members(z):
    entries={}; synsets={}
    with zipfile.ZipFile(z) as zp:
        for name in zp.namelist():
            if '/src/yaml/entries-' in name and name.endswith('.yaml'):
                doc=yaml.safe_load(zp.read(name)) or {}
                for spelling,posmap in doc.items():
                    for pos,rec in (posmap or {}).items():
                        for s in (rec or {}).get('sense',[]) or []:
                            sid=s.get('synset')
                            if sid: entries.setdefault(spelling,[]).append((pos,sid,s.get('id')))
            elif '/src/yaml/' in name and name.endswith('.yaml') and '/entries-' not in name:
                doc=yaml.safe_load(zp.read(name)) or {}
                for sid,rec in doc.items():
                    if isinstance(rec,dict) and rec.get('members'):
                        synsets[sid]=rec
    return entries,synsets

def main():
    if len(sys.argv)<4: raise SystemExit('usage: explore_oewn_graph.py ARCHIVE.zip seeds.txt output.csv')
    entries,synsets=read_yaml_members(sys.argv[1]); seeds=[x.strip() for x in pathlib.Path(sys.argv[2]).read_text().splitlines() if x.strip() and not x.startswith('#')]
    rows=[]
    for seed in seeds:
        for pos,sid,skey in entries.get(seed,[]):
            rec=synsets.get(sid,{})
            for member in rec.get('members',[]): rows.append((seed,pos,sid,'synonym',sid,member))
            for rel in RELATIONS:
                vals=rec.get(rel) or []
                if isinstance(vals,str): vals=[vals]
                for target in vals:
                    for member in synsets.get(target,{}).get('members',[]): rows.append((seed,pos,sid,rel,target,member))
    with open(sys.argv[3],'w',newline='',encoding='utf-8') as f:
        w=csv.writer(f); w.writerow(['seed','seed_pos','seed_synset','relation','target_synset','candidate']); w.writerows(sorted(set(rows)))
    print(f'wrote {len(set(rows))} source-derived one-hop candidates')
if __name__=='__main__': main()
