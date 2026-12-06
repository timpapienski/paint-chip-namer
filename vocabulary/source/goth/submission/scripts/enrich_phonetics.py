from __future__ import annotations
import argparse, collections, csv, hashlib, importlib.metadata, json, re
from pathlib import Path
import cmudict, yaml
try:
    Loader=yaml.CSafeLoader
except AttributeError:
    Loader=yaml.SafeLoader

VOWEL_RE=re.compile(r'.*[012]$')
STRESSED_RE=re.compile(r'.*[12]$')

def norm(x:str)->str:
    x=x.replace('_',' ').replace('’',"'").strip().lower()
    x=re.sub(r'(?<=\w)-(?=(of|and|the)\b)',' ',x)
    x=re.sub(r"[^a-z0-9' -]+",' ',x)
    x=re.sub(r'\s+',' ',x)
    return x.strip()

def strip_stress(phone:str)->str:
    return re.sub(r'[012]$','',phone)

def phonetic_record(phones):
    phones=list(phones)
    stressed=[i for i,p in enumerate(phones) if STRESSED_RE.match(p)]
    rhyme=None
    if stressed:
        i=stressed[-1]
        rhyme=' '.join(strip_stress(p) for p in phones[i:])
    return {
        'arpabet':' '.join(phones),
        'initialSound': strip_stress(phones[0]) if phones else None,
        'rhymeKey': rhyme,
        'syllables': sum(1 for p in phones if VOWEL_RE.match(p)),
    }

def load_senses(root:Path, wanted:set[tuple[str,str]]):
    senses=collections.defaultdict(list)
    files=sorted(root.glob('entries-*.yaml'))
    if not files: raise RuntimeError(f'No entries-*.yaml files found in {root}')
    for p in files:
        data=yaml.load(p.read_text(encoding='utf-8'),Loader=Loader)
        for lemma,bypos in data.items():
            if not isinstance(bypos,dict): continue
            n=norm(lemma)
            for pcode,obj in bypos.items():
                # OEWN splits heteronyms as n-1/n-2 or a-1/a-2; treat the prefix as POS.
                pos='noun' if str(pcode).startswith('n') else ('adjective' if str(pcode).startswith('a') else None)
                if pos is None or (n,pos) not in wanted: continue
                for sense in (obj or {}).get('sense',[]) or []:
                    senses[(n,pos)].append({'senseKey':sense.get('id'),'synsetId':sense.get('synset')})
    return senses

def sha256(path:Path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--selection',required=True)
    ap.add_argument('--wordnet-root',required=True,help='Open English WordNet src/yaml directory')
    ap.add_argument('--curation',required=True)
    ap.add_argument('--out',required=True)
    ap.add_argument('--wordnet-archive',default=None,help='Optional source ZIP for fingerprinting')
    a=ap.parse_args(); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    selected=json.load(open(a.selection,encoding='utf-8'))
    cfg=json.load(open(a.curation,encoding='utf-8'))
    wanted={(r['normalized'],r['pos']) for r in selected}
    senses=load_senses(Path(a.wordnet_root),wanted)
    cmu=cmudict.dict()
    records=[]
    for r in selected:
        key=(r['normalized'],r['pos'])
        sk=[x['senseKey'] for x in senses.get(key,[]) if x.get('synsetId')==r['primary_synset'] and x.get('senseKey')]
        if not sk:
            sk=[x['senseKey'] for x in senses.get(key,[]) if x.get('senseKey')]
        prons=cmu.get(r['word'].lower()) or cmu.get(r['normalized']) or []
        pmeta=[phonetic_record(p) for p in prons]
        phon={'available':bool(pmeta),'arpabet':None,'initialSound':None,'rhymeKey':None,'syllables':None,'alternativePronunciations':[]}
        if pmeta:
            phon.update(pmeta[0]); phon['alternativePronunciations']=pmeta[1:]
        records.append({
            'word':r['word'],'normalized':r['normalized'],'pos':r['pos'],'territory':r['territory'],'definition':r['definition'],
            'wordnet':{'synsetId':r['primary_synset'],'senseKeys':sk,'lexfile':r['lexfile']},
            'discovery':{'method':r['discovery_method'],'seed':r['seed'],'relationship':r['relationship']},
            'phonetics':phon,
        })
    # deterministic presentation order: nouns then adjectives, territory order from curation, then word
    terr_order={p:{t:i for i,t in enumerate(cfg['territory_quotas'][p])} for p in ('noun','adjective')}
    records.sort(key=lambda r:(0 if r['pos']=='noun' else 1,terr_order[r['pos']][r['territory']],r['word'].lower()))

    cmu_pkg=importlib.metadata.version('cmudict')
    cmu_data=Path(cmudict.__file__).parent/'data'/'cmudict.dict'
    cmu_license=Path(cmudict.__file__).parent/'data'/'LICENSE'
    source_meta={
        'openEnglishWordNet':{
            'name':'Open English WordNet','version':'2025 Edition','tag':'2025-edition','commit':'dc343f2683279ecbb13fab4e2fd778d7b162d287',
            'repositoryUrl':'https://github.com/globalwordnet/english-wordnet','websiteUrl':'https://en-word.net/','license':'CC BY 4.0 plus underlying Princeton WordNet license',
            'archiveSha256': sha256(Path(a.wordnet_archive)) if a.wordnet_archive else None,
        },
        'cmudict':{
            'name':'Carnegie Mellon Pronouncing Dictionary','distribution':'cmudict Python package','distributionVersion':cmu_pkg,
            'repositoryUrl':'https://github.com/cmusphinx/cmudict','packageUrl':'https://pypi.org/project/cmudict/1.1.3/','dataLicense':'Carnegie Mellon University CMUdict license',
            'cmudictDictSha256':sha256(cmu_data),'licenseSha256':sha256(cmu_license),
        }
    }
    doc={'schemaVersion':'paint-fiction-vocabulary-1.0','dimension':'goth','entryCount':len(records),'sources':source_meta,'entries':records}
    json.dump(doc,open(out/'goth_vocabulary.json','w',encoding='utf-8'),indent=2,ensure_ascii=False)

    fields=['word','pos','territory','definition','synset_id','sense_keys','lexfile','discovery_method','discovery_seed','discovery_relationship','phonetics_available','arpabet','initial_sound','rhyme_key','syllables','alternative_pronunciations']
    def flat(r):
        p=r['phonetics']; w=r['wordnet']; d=r['discovery']
        return {'word':r['word'],'pos':r['pos'],'territory':r['territory'],'definition':r['definition'],'synset_id':w['synsetId'],'sense_keys':' | '.join(w['senseKeys']),'lexfile':w['lexfile'],'discovery_method':d['method'],'discovery_seed':d['seed'],'discovery_relationship':d['relationship'],'phonetics_available':str(p['available']).lower(),'arpabet':p['arpabet'] or '','initial_sound':p['initialSound'] or '','rhyme_key':p['rhymeKey'] or '','syllables':'' if p['syllables'] is None else p['syllables'],'alternative_pronunciations':json.dumps(p['alternativePronunciations'],ensure_ascii=False,separators=(',',':'))}
    with open(out/'goth_vocabulary.csv','w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=fields); wr.writeheader(); wr.writerows(flat(r) for r in records)

    by_key={(r['pos'],norm(r['word'])):r for r in records}
    sample=[]
    for pos in ('noun','adjective'):
        for w in cfg['editorial_sample_50'][pos]:
            rec=by_key.get((pos,norm(w)))
            if not rec: raise RuntimeError(f'Editorial sample missing: {pos} {w}')
            sample.append(rec)
    with open(out/'editorial_sample_50.csv','w',newline='',encoding='utf-8') as f:
        wr=csv.DictWriter(f,fieldnames=fields); wr.writeheader(); wr.writerows(flat(r) for r in sample)

    posc=collections.Counter(r['pos'] for r in records); disc=collections.Counter(r['discovery']['method'] for r in records)
    avail=[r for r in records if r['phonetics']['available']]
    pcov={p:{'available':sum(1 for r in records if r['pos']==p and r['phonetics']['available']),'total':posc[p]} for p in ('noun','adjective')}
    for p in pcov: pcov[p]['coverage']=round(pcov[p]['available']/pcov[p]['total'],4)
    counts={
        'total':len(records),'pos':dict(posc),'uniqueSurfaceForms':len({r['normalized'] for r in records}),
        'discovery':{'seed':disc['seed'],'graph':disc['graph'],'seedProportion':round(disc['seed']/len(records),4),'graphProportion':round(disc['graph']/len(records),4)},
        'phonetics':{'available':len(avail),'missing':len(records)-len(avail),'coverage':round(len(avail)/len(records),4),'byPos':pcov,'withAlternativePronunciations':sum(1 for r in records if r['phonetics']['alternativePronunciations'])},
        'multiwordEntries':sum(1 for r in records if ' ' in r['normalized']),
        'territories':{p:dict(collections.Counter(r['territory'] for r in records if r['pos']==p)) for p in ('noun','adjective')},
        'sources':source_meta,
    }
    json.dump(counts,open(out/'counts.json','w',encoding='utf-8'),indent=2,ensure_ascii=False)
    print(json.dumps(counts,indent=2,ensure_ascii=False))
if __name__=='__main__': main()
