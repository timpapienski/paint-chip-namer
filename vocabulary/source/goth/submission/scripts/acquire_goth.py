from __future__ import annotations
import argparse, collections, csv, json, re, sys
from pathlib import Path
import yaml
try:
    Loader=yaml.CSafeLoader
except AttributeError:
    Loader=yaml.SafeLoader

REL_WEIGHT_N={'hyponym':70,'holo_part':62,'mero_part':62,'hypernym':42,'holo_substance':50,'mero_substance':50,'holo_member':50,'mero_member':50}
REL_WEIGHT_A={'similar':66,'similar_reverse':66,'also':54,'also_reverse':54,'attribute':40}
REL_KEYS={'hypernym','mero_part','mero_substance','mero_member','similar','also','attribute'}

def norm(x:str)->str:
    x=x.replace('_',' ').replace('’',"'").strip().lower()
    x=re.sub(r'(?<=\w)-(?=(of|and|the)\b)',' ',x)
    x=re.sub(r"[^a-z0-9' -]+",' ',x)
    x=re.sub(r'\s+',' ',x)
    return x.strip()

def load_synsets(root:Path):
    synsets={}; member_index=collections.defaultdict(list)
    files=sorted(root.glob('noun.*.yaml'))+sorted(root.glob('adj.*.yaml'))
    if not files: raise RuntimeError(f'No noun.*.yaml/adj.*.yaml files found in {root}')
    for p in files:
        lexfile=p.stem
        data=yaml.load(p.read_text(encoding='utf-8'),Loader=Loader)
        for sid,s in data.items():
            pcode=s.get('partOfSpeech')
            if pcode not in {'n','a','s'}: continue
            members=s.get('members',[]) or []
            definition=' '.join(s.get('definition',[]) or [])
            synsets[sid]={'id':sid,'pos':'noun' if pcode=='n' else 'adjective','members':members,'definition':definition,'lexfile':lexfile,'relations':{k:list(v) for k,v in s.items() if k in REL_KEYS and isinstance(v,list)}}
            for m in members: member_index[(norm(m),'noun' if pcode=='n' else 'adjective')].append(sid)
    reverse=collections.defaultdict(lambda:collections.defaultdict(list))
    for sid,s in synsets.items():
        for rel,tgts in s['relations'].items():
            for tid in tgts:
                if tid not in synsets: continue
                if rel=='hypernym': rr='hyponym'
                elif rel.startswith('mero_'): rr='holo_'+rel.split('_',1)[1]
                elif rel in {'similar','also'}: rr=rel+'_reverse'
                else: continue
                reverse[tid][rr].append(sid)
    return synsets,member_index,reverse

def choose_exact_sense(sids, synsets, pos, territory, cfg, territory_tokens):
    prefs=cfg.get('preferred_noun_lexfiles',{}).get(territory,[]) if pos=='noun' else []
    def score(sid):
        s=synsets[sid]; sc=0
        if pos=='noun' and s['lexfile'] in prefs: sc += 100 - prefs.index(s['lexfile'])
        d=set(norm(s['definition']).split())
        sc += 2*len(d & territory_tokens)
        sc -= max(0,len(s['definition'])-180)/100
        return (sc, sid)
    return max(sids,key=score)

def build_graph_map(seeds, synsets, member_index, reverse):
    # Only unique-sense exact seeds are graph roots; this is the anti-polysemy guard.
    best={}
    for terr,obj in seeds['territories'].items():
        for key,pos in [('nouns','noun'),('modifiers','adjective')]:
            weights=REL_WEIGHT_N if pos=='noun' else REL_WEIGHT_A
            for raw in obj.get(key,[]):
                ids=member_index.get((norm(raw),pos),[])
                if len(ids)!=1: continue
                sid=ids[0]; s=synsets[sid]
                rels=collections.defaultdict(list)
                for rel,tgts in s['relations'].items(): rels[rel].extend(tgts)
                for rel,tgts in reverse.get(sid,{}).items(): rels[rel].extend(tgts)
                for rel,tgts in rels.items():
                    if rel not in weights: continue
                    for tid in tgts:
                        ts=synsets.get(tid)
                        if not ts or ts['pos']!=pos: continue
                        for member in ts['members']:
                            key2=(pos,terr,norm(member))
                            rec={'word':member,'normalized':norm(member),'pos':pos,'territory':terr,'discovery_method':'graph','seed':raw,'relationship':rel,'primary_synset':tid,'lexfile':ts['lexfile'],'definition':ts['definition'],'score':weights[rel]}
                            if key2 not in best or rec['score']>best[key2]['score']: best[key2]=rec
    return best

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--wordnet-root',required=True,help='Open English WordNet src/yaml directory')
    ap.add_argument('--seeds',required=True)
    ap.add_argument('--curation',required=True)
    ap.add_argument('--out',required=True)
    a=ap.parse_args(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    seeds=json.load(open(a.seeds,encoding='utf-8')); cfg=json.load(open(a.curation,encoding='utf-8'))
    synsets,member_index,reverse=load_synsets(Path(a.wordnet_root))
    exclusions={norm(x) for x in cfg['editorial_exclusions']}
    terr_tokens={t:{tok for key in ('nouns','modifiers') for x in obj.get(key,[]) for tok in norm(x).split() if len(tok)>3} for t,obj in seeds['territories'].items()}

    # Exact editorial seed candidates only.
    exact=collections.defaultdict(list)
    for terr,obj in seeds['territories'].items():
        for skey,pos in [('nouns','noun'),('modifiers','adjective')]:
            for order,raw in enumerate(obj.get(skey,[])):
                n=norm(raw)
                if n in exclusions: continue
                ids=member_index.get((n,pos),[])
                if not ids: continue
                sid=choose_exact_sense(ids,synsets,pos,terr,cfg,terr_tokens[terr]); s=synsets[sid]
                spelling=next((m for m in s['members'] if norm(m)==n),raw)
                exact[(pos,terr)].append({'word':spelling,'normalized':n,'pos':pos,'territory':terr,'discovery_method':'seed','seed':raw,'relationship':'exact_lemma','primary_synset':sid,'lexfile':s['lexfile'],'definition':s['definition'],'score':1000-order})

    # Curated graph entries are included only when the requested word is still
    # actually reachable by one hop from an unambiguous exact editorial seed.
    graph_all=build_graph_map(seeds,synsets,member_index,reverse)
    graph=collections.defaultdict(list); graph_missing=[]
    for pos,byterr in cfg['graph_discovery_allowlist'].items():
        for terr,words in byterr.items():
            for w in words:
                rec=graph_all.get((pos,terr,norm(w)))
                if not rec: graph_missing.append((pos,terr,w))
                else: graph[(pos,terr)].append(rec)
    if graph_missing:
        raise RuntimeError(f'Curated graph entries no longer validate ({len(graph_missing)}): {graph_missing[:20]}')

    selected=[]; used=set(); counts=collections.Counter()
    def add(rec,forced=False):
        if rec['normalized'] in used: return False
        r=dict(rec); r['editorial_forced']=bool(forced)
        selected.append(r); used.add(r['normalized']); counts[(r['pos'],r['territory'])]+=1; return True

    # Graph discoveries first: intentional exploration budget and provenance.
    for pos in ('noun','adjective'):
        for terr in cfg['territory_quotas'][pos]:
            for rec in sorted(graph[(pos,terr)],key=lambda x:(-x['score'],x['word'].lower())): add(rec,True)

    # Force the editorial 50 sample if exact-seed sourced (graph sample entries are already present).
    sample_norm={pos:{norm(x) for x in cfg['editorial_sample_50'][pos]} for pos in ('noun','adjective')}
    for pos in ('noun','adjective'):
        for terr in cfg['territory_quotas'][pos]:
            for rec in exact[(pos,terr)]:
                if rec['normalized'] in sample_norm[pos]: add(rec,True)

    # Fill balanced territory quotas from exact seed lemmas. Prefer specificity:
    # compounds, uncommon lexfiles and longer concrete forms over generic singletons.
    generic={'time','hour','minute','second','year','age','future','past','hand','touch','letter','dream','hope','faith','water','stone','cell','platform','black','dark','death','love'}
    def rank(rec):
        wc=len(rec['word'].split()); n=len(rec['word']); concrete=1 if rec['lexfile'] in {'noun.artifact','noun.person','noun.location','noun.body','noun.plant','noun.animal','noun.substance','noun.time','noun.object','noun.phenomenon'} else 0
        return ((20 if wc>1 else 0)+(8 if concrete else 0)+(min(n,24)/10)-(12 if rec['normalized'] in generic else 0)+rec['score']/10000, rec['word'].lower())
    for pos in ('noun','adjective'):
        for terr,quota in cfg['territory_quotas'][pos].items():
            for rec in sorted(exact[(pos,terr)],key=rank,reverse=True):
                if counts[(pos,terr)]>=quota: break
                add(rec)
            if counts[(pos,terr)]<quota:
                raise RuntimeError(f'Unable to fill {pos}/{terr}: {counts[(pos,terr)]}/{quota}')

    if len(selected)!=1000: raise RuntimeError(f'Expected 1000 entries, got {len(selected)}')
    pc=collections.Counter(r['pos'] for r in selected)
    if pc!={'noun':700,'adjective':300}: raise RuntimeError(f'POS mismatch: {pc}')
    if len(used)!=1000: raise RuntimeError('Surface duplicate detected')
    # Verify all 50 sample words survived global de-duplication.
    for pos in ('noun','adjective'):
        missing=sample_norm[pos]-{r['normalized'] for r in selected if r['pos']==pos}
        if missing: raise RuntimeError(f'Missing editorial sample {pos}: {sorted(missing)}')

    fields=['word','normalized','pos','territory','discovery_method','seed','relationship','primary_synset','lexfile','definition','editorial_forced']
    with open(out/'selection_manifest.csv','w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows([{k:r[k] for k in fields} for r in selected])
    json.dump(selected,open(out/'selection_manifest.json','w',encoding='utf-8'),indent=2,ensure_ascii=False)
    stats={'total':len(selected),'pos':dict(pc),'discovery':dict(collections.Counter(r['discovery_method'] for r in selected)),'territories':{pos:{t:counts[(pos,t)] for t in cfg['territory_quotas'][pos]} for pos in ('noun','adjective')}}
    json.dump(stats,open(out/'selection_stats.json','w'),indent=2)
    print(json.dumps(stats,indent=2))
if __name__=='__main__': main()
