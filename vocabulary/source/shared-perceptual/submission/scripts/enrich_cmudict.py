#!/usr/bin/env python3
"""Recompute CMUdict exact-headword phonetic metadata for a JSON entry list."""
from __future__ import annotations
import json,re,sys,cmudict
D=cmudict.dict()
def meta(p):
    initial=re.sub(r'\d','',p[0]) if p else ''
    stressed=[i for i,x in enumerate(p) if re.search(r'[12]$',x)]
    if stressed: i=stressed[-1]
    else:
        vowels=[i for i,x in enumerate(p) if re.search(r'\d$',x)]; i=vowels[-1] if vowels else max(0,len(p)-1)
    return {'arpabet':' '.join(p),'initial_sound':initial,'rhyme_key':' '.join(re.sub(r'\d','',x) for x in p[i:]),'syllable_count':sum(bool(re.search(r'\d$',x)) for x in p)}
if len(sys.argv)!=3: raise SystemExit('usage: enrich_cmudict.py input.json output.json')
data=json.load(open(sys.argv[1],encoding='utf-8'))
for r in data:
    key=(r.get('entry') or r.get('text')).casefold(); r['pronunciations']=[meta(p) for p in D.get(key,[])]
json.dump(data,open(sys.argv[2],'w',encoding='utf-8'),indent=2,ensure_ascii=False); print(len(data))
