#!/usr/bin/env python3
"""Rebuild the primary JSON interchange from the retained source and editorial snapshots."""
from __future__ import annotations
import json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
source=json.loads((ROOT/'validation/source_records_500.json').read_text())
assign=json.loads((ROOT/'validation/perceptual_assignments_500.json').read_text())
entries=[]
for r in sorted(source,key=lambda x:x['entry'].casefold()):
    a=assign[r['entry']]; pr=r.get('pronunciations') or []
    initials=sorted({x['initial_sound'] for x in pr if x.get('initial_sound')}); rhymes=sorted({x['rhyme_key'] for x in pr if x.get('rhyme_key')})
    buckets=a['chromatic_buckets']+a['family_fallbacks']+['neutral:'+x for x in a['neutral_buckets']]
    entries.append({'text':r['entry'],'grammatical_class':'adjective' if r['pos']=='a' else 'noun_adjunct','source_pos':r['pos'],'source_territory':r.get('territory'),
      'wordnet':{'edition':'Open English WordNet 2025 Edition','sense_keys':r.get('sense_keys',[]),'synset_ids':r.get('synset_ids',[]),'acquisition_method':r.get('selection'),**({'graph_path':r['graph_path']} if r.get('graph_path') else {}),'lexical_source':r.get('lexical_source')},
      'phonetics':{'source':'CMUdict 1.1.3' if pr else None,'pronunciations':pr,'initial_keys':initials,'rhyme_keys':rhymes},
      'perceptual':{**a,'bucket_ids':buckets,'classification_source':'editorial judgment'}})
out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'rebuild_entries.json'); out.write_text(json.dumps(entries,indent=2,ensure_ascii=False)+'\n'); print(out)
