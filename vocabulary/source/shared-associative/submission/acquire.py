import argparse, csv, hashlib, json, re, zipfile, pathlib, collections, itertools, unicodedata, yaml, cmudict
P=pathlib.Path(__file__).parent
parser=argparse.ArgumentParser(); parser.add_argument('archive',type=pathlib.Path); parser.add_argument('--review',action='store_true'); args=parser.parse_args()
normalize=lambda s:' '.join(unicodedata.normalize('NFKC',s).casefold().replace('_',' ').split())
sha=lambda b:hashlib.sha256(b).hexdigest()
seeds={t:[x.strip() for x in s.split(',')] for t,s in (l.strip().split('|',1) for l in (P/'seeds.txt').read_text().splitlines() if l.strip())}
entries=collections.defaultdict(list); syn={}; z=zipfile.ZipFile(args.archive)
for f in z.namelist():
 if re.search(r'/entries-[^/]+\.yaml$',f):
  for lemma,v in yaml.load(z.read(f),Loader=yaml.CSafeLoader).items():
   for pos,data in v.items():
    if pos.split('-')[0]!='n':continue
    for sense in data.get('sense',[]):entries[normalize(lemma)].append((lemma,sense['id'],sense['synset']))
 elif re.search(r'/noun\.[^/]+\.yaml$',f):
  for sid,v in yaml.load(z.read(f),Loader=yaml.CSafeLoader).items():syn[sid]=(f.rsplit('/',1)[1].removesuffix('.yaml'),v)
print('index',len(entries),len(syn),flush=True)
# Undirected adjacency retaining true source orientation; inverse edges identified explicitly.
adj=collections.defaultdict(list); relations=collections.Counter()
for sid,(_,v) in syn.items():
 for k,vs in v.items():
  if not isinstance(vs,list):continue
  for dest in vs:
   if isinstance(dest,str) and dest in syn:
    adj[sid].append((dest,k)); adj[dest].append((sid,'inverse:'+k));relations[k]+=1
seedkeys={normalize(w) for ws in seeds.values() for w in ws}; pron=cmudict.dict()
# Limit to readily interpretable ordinary vocabulary; the next editorial pass selects candidates from this pool.
exclude=set('person thing object entity artifact equipment tool implement instrument device furniture clothing garment footwear food plant animal weather habitat family relative document event activity transition interruption discovery accomplishment arrangement condition situation circumstance establishment institution organization structure apparatus accessory natural object legal document vehicle communication device electrical device school supplies sporting equipment architectural feature cooking utensil serving dish agricultural implement office equipment passenger vehicle municipal building public building'.split('|'))
exclude.update(['person','thing','object','entity','artifact','equipment','tool','implement','instrument','device','furniture','clothing','garment','footwear','food','plant','animal','weather','habitat','family','relative','document','event','activity','transition','interruption','discovery','accomplishment','arrangement','condition','situation','circumstance','establishment','institution','organization','structure','apparatus','accessory','natural object','legal document','vehicle','communication device','electrical device','school supplies','sporting equipment','architectural feature','cooking utensil','serving dish','agricultural implement','office equipment','passenger vehicle','municipal building','public building'])
# Territory lexfile priors reduce wrong-sense traversal (not a claim of source classification).
priors={'Domestic life':['artifact','food'],'Childhood and education':['artifact','act','person','group','cognition'],'Public life':['artifact','location','person','group','act'],'Commerce and employment':['artifact','person','act','possession','group'],'Bureaucracy and institutions':['communication','person','group','act','artifact'],'Clothing and possessions':['artifact','possession'],'Food and hospitality':['food','artifact','person','act','location'],'Travel and transportation':['artifact','act','person','location','event'],'Recreation and culture':['artifact','act','communication','person'],'Architecture and inhabited environments':['artifact','location'],'Nature and living things':['animal','plant','object','phenomenon','substance','artifact'],'Communication and technology':['artifact','communication','person'],'Human relationships and social circumstances':['person','group','act','event','communication','relation'],'Time change and life events':['event','act','time','state','communication'],'Miscellaneous human artifacts':['artifact']}
def rank_sense(s,territory):
 cat=syn.get(s[2],('',{}))[0].split('.')[-1]; return (cat in priors[territory],-priors[territory].index(cat) if cat in priors[territory] else -99)
def senses(w,t):return sorted([s for s in entries.get(normalize(w),[]) if s[2] in syn],key=lambda s:rank_sense(s,t),reverse=True)
matched={}; candidates={}; missing=[]; explored=collections.Counter()
for t,words in seeds.items():
 matched[t]=[]; pool={}
 for w in words:
  ss=senses(w,t)
  if not ss:missing.append((t,w));continue
  s=ss[0]; matched[t].append((w,s)); root=s[2]
  # Traverse one and two hops, with second hop constrained to children of a parent or part/whole relations.
  for dest,rel in adj[root]:
   paths=[(dest,[(root,rel,dest)])]
   if rel in ('hypernym','inverse:hypernym') or 'mero' in rel or 'holo' in rel:
    for d2,r2 in adj[dest]:
     if d2!=root and (r2=='inverse:hypernym' or 'mero' in r2 or 'holo' in r2):paths.append((d2,[(root,rel,dest),(dest,r2,d2)]))
   for d,path in paths:
    explored[t]+=1; cat,v=syn[d]; cat=cat.split('.')[-1]
    if cat not in priors[t]:continue
    for lemma in v.get('members',[]):
     key=normalize(lemma)
     if key in seedkeys or key in exclude or not re.fullmatch(r"[a-z][a-z '-]{2,26}",lemma) or len(lemma.split())>3:continue
     if any(p in lemma for p in ['genus ','family ','species ','order ']):continue
     ss2=[s2 for s2 in entries.get(key,[]) if s2[2]==d and s2[0]==lemma]
     if not ss2:continue
     score=(len(path)==1, len(lemma.split())==1, len(lemma)<15, key in pron)
     rec=(score,ss2[0],w,path)
     if key not in pool or rec[0]>pool[key][0]:pool[key]=rec
 candidates[t]=pool
 print(t,'seeds',len(matched[t]),'graph',len(pool),flush=True)
if args.review:
 with (P/'graph_candidates.txt').open('w') as f:
  for t,pool in candidates.items():
   f.write(t+'|'+', '.join(k for k,v in sorted(pool.items(),key=lambda x:(x[1][0],x[0]),reverse=True)[:230])+'\n')
 with (P/'matched_seeds.txt').open('w') as f:
  for t,ws in matched.items():f.write(t+'|'+', '.join(w for w,s in ws)+'\n')
 quit()
# Explicit human-readable editorial candidate selections, separate from search seeds.
choices={t:[w.strip() for w in s.split(',')] for t,s in (l.split('|',1) for l in (P/'graph_selection.txt').read_text().splitlines())}
rows=[]; used=set(); seen_synsets=set(); rejected=[]; rejected_counts=collections.Counter()
# Reject synonyms for the same selected sense, not unrelated homographs.
# Exclude closely redundant spelling/inflection variants by hand.
variant_groups=['banister bannister','coffeepot|coffee pot','boardinghouse|boarding house','taxi taxicab','trolley streetcar tram','movie theater|cinema','pocket watch|wristwatch','sofa divan','headstone tombstone gravestone','schoolroom classroom','schoolmaster headmaster','footpath walkway','paving stone|cobblestone','pajamas pajama','trousers slacks','slippers slip-on','vest waistcoat','sweater pullover','paycheck|pay envelope','caboose|railcar','whiskey|whisky','kiosk|booth','trunk|trunks','schoolbag backpack','pupil|schoolmate','muffler scarf','motorbike motorcycle','diner|eatery','seesaw|teeter','staircase|stairway','stove|range','pocketbook handbag','broom|broomstick','reel|spool','shutter|window shutter','stool|footstool','footlight|spotlight','wedding|marriage','reunion|homecoming']
# Only explicit near-duplicates from this list; entries with materially distinct referents remain allowed.
variant_groups=['banister bannister','coffeepot|coffee pot','boardinghouse|boarding house','taxi taxicab','pajamas pajama','motorbike motorcycle','staircase|stairway','headstone tombstone gravestone','trolley streetcar tram']
variants={}
for i,g in enumerate(variant_groups):
 for w in (g.split('|') if '|' in g else g.split()):variants[normalize(w)]=i
used_variants=set()
# Prefer more concrete editorial seeds, with common broad anchors excluded from final output.
def add(t,s,origin,seed,path):
 lemma,sk,sid=s; key=normalize(lemma)
 reason=None
 if key in used:reason='normalized duplicate'
 elif key in exclude:reason='generic graph anchor'
 elif sid in seen_synsets:reason='redundant selected synset'
 elif key in variants and variants[key] in used_variants:reason='spelling or close lexical variant'
 if reason:rejected_counts[reason]+=1;rejected.append([t,lemma,origin,reason]);return False
 cat,v=syn[sid]; ps=[]
 # Exact CMUdict lookup only, no invented compound concatenation.
 for p in pron.get(key,[]):
  stressed=[i for i,x in enumerate(p) if x.endswith(('1','2'))]; vowels=[i for i,x in enumerate(p) if x[-1:].isdigit()]; idx=(stressed or vowels or [0])[-1]
  ps.append({'arpabet':p,'initial':re.sub(r'\d','',p[0]),'rhyme':' '.join(re.sub(r'\d','',x) for x in p[idx:]),'syllable_count':len(vowels)})
 row={'text':lemma,'normalized':key,'pos':'n','grammatical_class':'noun','semantic_territory':t,'source':'Open English WordNet 2025 Edition','sense_key':sk,'synset_id':sid,'lexical_file':cat,'definition':v.get('definition',[]),'discovery_method':origin,'editorial_seed':seed,'graph_path':[{'from':a,'relation':b,'to':c} for a,b,c in path],'pronunciations':ps,'initial_phonetic_keys':list(dict.fromkeys(p['initial'] for p in ps)),'rhyme_keys':list(dict.fromkeys(p['rhyme'] for p in ps))}
 rows.append(row);used.add(key);seen_synsets.add(sid)
 if key in variants:used_variants.add(variants[key])
 return True
# Protect the prompt's illustrative seeds and select graph candidates only if they are actually present in the recorded neighborhood.
examples={'thermos','turnstile','accordion','affidavit','vestibule','custodian','colander','banister','galoshes','envelope','radiator','lunchbox'}
for t,ss in matched.items():
 for w,s in ss:
  if normalize(w) in examples:add(t,s,'direct_seed',w,[])
for t,words in choices.items():
 for w in words:
  key=normalize(w)
  if key not in candidates[t]:rejected.append([t,w,'graph_selection','not in verified graph pool']);rejected_counts['not in verified graph pool']+=1;continue
  score,s,seed,path=candidates[t][key];add(t,s,'graph_discovery',seed,path)
# Round-robin over seed territories prevents a dense domain from overwhelming selection.
# Specific anchors appear earlier in each list; generic anchors are excluded.
queues={t:iter(ss) for t,ss in matched.items()}; active=list(queues)
while len(rows)<1000 and active:
 for t in active.copy():
  if len(rows)>=1000:break
  try:w,s=next(queues[t])
  except StopIteration:active.remove(t);continue
  add(t,s,'direct_seed',w,[])
assert len(rows)==1000,len(rows)
assert len({r['normalized'] for r in rows})==1000
for r in rows:
 assert (r['text'],r['sense_key'],r['synset_id']) in entries[r['normalized']]
 assert r['synset_id'] in syn and r['text'] in syn[r['synset_id']][1]['members']
 if r['discovery_method']=='graph_discovery':
  assert r['normalized'] not in seedkeys
  for a in r['graph_path']:assert (a['to'],a['relation']) in adj[a['from']]
  assert r['graph_path'][-1]['to']==r['synset_id']
rows.sort(key=lambda r:(r['semantic_territory'],r['normalized']))
counts={'status':'source-validated candidates; provisional editorial/interchange acceptance','unique_entries':len(rows),'grammatical_classes':{'noun':len(rows)},'semantic_territories':dict(collections.Counter(r['semantic_territory'] for r in rows)),'discovery_methods':dict(collections.Counter(r['discovery_method'] for r in rows)),'phonetic_coverage':sum(bool(r['pronunciations']) for r in rows),'alternative_pronunciation_coverage':sum(len(r['pronunciations'])>1 for r in rows),'wordnet_normalized_noun_index_size':len(entries),'wordnet_noun_synsets':len(syn),'source_graph_relation_counts':dict(relations),'graph_path_visits_by_territory':dict(explored),'graph_candidate_counts_by_territory':{t:len(p) for t,p in candidates.items()},'direct_seed_search_misses':len(missing),'selection_rejections':dict(rejected_counts),'source_fingerprints':{'wordnet_archive_sha256':sha(args.archive.read_bytes()),'wordnet_archive_comment':z.comment.decode(),'cmudict_version':cmudict.__version__,'cmudict_dictionary_sha256':sha(cmudict.dict_stream().read())}}
(P/'counts.json').write_text(json.dumps(counts,indent=2)+'\n')
(P/'associative_vocabulary.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False)+'\n')
def writecsv(name,rs):
 with (P/name).open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rs)
writecsv('associative_vocabulary.csv',rows)
# Editorial sample deliberately mixes source discoveries and direct matches, not a statistical sample.
review_terms='thermos,turnstile,accordion,affidavit,vestibule,custodian,colander,banister,galoshes,envelope,radiator,lunchbox,washbasin,highboy,featherbed,kaleidoscope,schoolhouse,slingshot,kiosk,motorcade,haberdashery,bodega,brickyard,indenture,loophole,portmanteau,mantilla,tiffin,percolator,smorgasbord,skycap,drawbridge,wherry,loge,nickelodeon,handloom,lanai,quoin,woodshed,thundershower,quill,hectograph,loupe,readout,rendezvous,schoolmate,potlatch,rite,tinderbox,shoehorn'.split(',')
lookup={r['normalized']:r for r in rows}; sample=[lookup[k] for k in review_terms if k in lookup]; sample+= [r for r in rows if r not in sample and r['discovery_method']=='graph_discovery'][:50-len(sample)];assert len(sample)==50
writecsv('editorial_sample_50.csv',sample)
with (P/'editorial_exclusions.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['territory','candidate','origin','reason']);w.writerows(rejected)
with (P/'unmatched_seeds.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f);w.writerow(['territory','seed']);w.writerows(missing)
(P/'WORDNET_LICENSE.md').write_bytes(z.read(next(n for n in z.namelist() if n.endswith('/LICENSE.md'))))
(P/'CMUDICT_LICENSE.txt').write_text(cmudict.license_string())
print(json.dumps({k:counts[k] for k in ['unique_entries','semantic_territories','discovery_methods','phonetic_coverage','alternative_pronunciation_coverage','selection_rejections','source_fingerprints']},indent=2))
