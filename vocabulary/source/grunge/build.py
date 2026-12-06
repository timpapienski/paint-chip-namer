import zipfile,yaml,re,collections, pathlib,json,csv,hashlib,cmudict,random
P=pathlib.Path('/mnt/data/grunge_work'); z=zipfile.ZipFile('/mnt/data/english-wordnet-2025-edition.zip')
load=lambda p: yaml.load(z.read(p),Loader=yaml.CSafeLoader)
entries={}; syn={}; domain={}
for p in z.namelist():
 if '/src/yaml/entries-' in p and p.endswith('.yaml'):
  entries.update(load(p))
 elif re.search(r'/src/yaml/(noun|adj|adv|verb)\..*\.yaml$',p):
  d=load(p); syn.update(d); domain.update({k:pathlib.Path(p).stem for k in d})
print('entries',len(entries),'synsets',len(syn))
# Source-matching editorial seed pool, preserve source spelling; case insensitive unique.
lookup=collections.defaultdict(list)
for w,ps in entries.items(): lookup[w.casefold()].append((w,ps))
seeds={}; cat=None
for line in (P/'seeds.txt').read_text().splitlines():
 if line.startswith('['): cat=line[1:-1]; seeds[cat]=[]
 else: seeds[cat]+= [x.strip() for x in line.split(',') if x.strip()]
accepted={}; missing=collections.defaultdict(list)
for cat,words in seeds.items():
 for w in words:
  if w.casefold() in accepted: continue
  opts=lookup[w.casefold()]; poss=('a','s') if cat=='modifiers' else ('n',)
  match=next(((sw,pos,ps[pos]) for sw,ps in opts for pos in poss if pos in ps),None)
  if match:
   sw,pos,rec=match; accepted[w.casefold()]={'entry':sw,'pos':pos,'territory':cat,'sense_keys':[s['id'] for s in rec['sense']],'synset_ids':[s['synset'] for s in rec['sense']],'selection':'editorial seed matched to source'}
  else: missing[cat].append(w)
print('matched',collections.Counter(x['territory'] for x in accepted.values()))
# Expand graph one hop from source synsets. Export potential candidates for actual review.
related=collections.defaultdict(set)
for x in accepted.values():
 for sid in x['synset_ids']:
  s=syn.get(sid,{})
  for rel in ('hyponym','hypernym','mero_part','mero_member','mero_substance','similar','also','attribute'):
   for target in s.get(rel,[]):
    if isinstance(target,str):
     for member in syn.get(target,{}).get('members',[]):
      if member.casefold() not in accepted: related[member].add((x['territory'],x['entry'],sid,rel,target))
  for member in s.get('members',[]):
   if member.casefold() not in accepted: related[member].add((x['territory'],x['entry'],sid,'synonym',sid))
(P/'related.json').write_text(json.dumps({k:sorted(v) for k,v in related.items()},indent=1))
(P/'matched.json').write_text(json.dumps(accepted,indent=1)); (P/'missing.json').write_text(json.dumps(missing,indent=1))
for cat in seeds:
 print('\n',cat,':',', '.join(k for k,v in sorted(related.items(),key=lambda kv:(-len(kv[1]),kv[0])) if any(t[0]==cat for t in v))[:2500])
