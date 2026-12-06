import json, pathlib, sys
from oewn_index import WordNet
from finalize_steampunk import read_pronunciations

downloads, cache, cmudict_data, root = map(pathlib.Path, sys.argv[1:])
index = WordNet(downloads / "english-wordnet-2025-edition.zip", cache)
dict_ = read_pronunciations(cmudict_data / "cmudict.dict")
def read(file):
 return json.loads((root/file).read_text(encoding="utf-8"))
def save(file,obj):
 (root/file).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+"\n",encoding="utf-8",newline="\n")
def targeted(r, spelling, sid, reason):
 wanted=r["pos"]
 replacement=index.match(spelling,wanted,sid)
 assert replacement and replacement["entry"]==spelling, (spelling,sid)
 senses=[(k,s) for k,s in zip(replacement["sense_keys"],replacement["synset_ids"],strict=True) if s==sid]
 prons=dict_.get(spelling.casefold(),[])
 changes=(r["entry"],r["territory"],r["synset_ids"],spelling,sid,reason)
 r.pop("graph_path",None)
 r.update(entry=spelling, source_entry_file=replacement["source_entry_file"],
          sense_keys=[k for k,_ in senses],synset_ids=[sid],selection="editorial seed matched to source",
          pronunciations=prons,pronunciation_source="CMUdict 1.1.3 exact headword" if prons else None)
 return dict(zip(("submitted_entry","territory","submitted_synsets","proposal","verified_synset","reason"),changes))
def recount(data):
 rows=data["records"]; assert len({r["entry"].casefold() for r in rows})==len(rows)
 c=data["counts"];c["exact_pronunciation_entries"]=sum(bool(r["pronunciations"]) for r in rows)
 c["missing_pronunciation_entries"]=len(rows)-c["exact_pronunciation_entries"]
 c["graph_discoveries"]=sum(r["selection"]=="graph discovery" for r in rows)
 c["editorial_seed_matches"]=len(rows)-c["graph_discoveries"]
 return data
ox=read("oxytocin-normalized.json")
oc=[]
for old,word,sid in (("ceramic","earthen","02916363-a"),("hand-me-down","bygone","01733151-s")):
 r=next(r for r in ox["records"] if r["entry"]==old and r["pos"]=="a")
 oc.append(targeted(r,word,sid,"Replace the adjective copy of a shared spelling while preserving the original noun and adjective quotas."))
save("oxytocin-conditional-normalized.json",recount(ox))
a=read("associative-normalized.json")
ac=[]
for old,word,sid,why in (
 ("thermos","vacuum flask","04525427-n","Use a verified generic surface form for the domestic object."),
 ("column","colonnade","03075164-n","Use a specific architectural structure without duplicating the selected pillar synset."),
 ("form","form","06485234-n","Use the printed document sense for Bureaucracy and institutions."),
 ("bowl","bowl","02884435-n","Use the household vessel sense for Domestic life."),
 ("bill","corkage","13329017-n","Use a specific restaurant charge without duplicating the selected invoice synset."),
 ("Host","host","10206749-n","Use the person who welcomes guests sense for Food and hospitality."),
):
 r=next(r for r in a["records"] if r["entry"]==old)
 ac.append(targeted(r,word,sid,why))
save("associative-conditional-normalized.json",recount(a))
by_sid={}
for row in a["records"]:
 by_sid.setdefault(row["synset_ids"][0],[]).append(row["entry"])
print("Revised selected synset overlaps", {sid:terms for sid,terms in by_sid.items() if len(terms)>1})
save("editorial-proposals.json",{"oxytocin":oc,"associative":ac})
