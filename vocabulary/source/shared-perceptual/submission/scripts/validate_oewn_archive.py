#!/usr/bin/env python3
"""Validate Paint Fiction lexical records against an OEWN source ZIP.

Usage:
  python validate_oewn_archive.py english-wordnet-2025-edition.zip ../validation/source_records_500.json
"""
from __future__ import annotations
import hashlib, json, pathlib, sys, zipfile, yaml
EXPECTED_SHA256 = "09f8de8c640e461a8e7c57e916fb27fa5a6274ec9c723067a51fc85aa7ad8fbd"

def load_entries(zpath):
    out={}
    with zipfile.ZipFile(zpath) as z:
        names=[n for n in z.namelist() if '/src/yaml/entries-' in n and n.endswith('.yaml')]
        for name in names:
            doc=yaml.safe_load(z.read(name)) or {}
            for spelling, posmap in doc.items():
                out.setdefault(spelling,{})
                for pos, rec in (posmap or {}).items():
                    senses=(rec or {}).get('sense') or []
                    out[spelling][pos]={
                        'sense_keys':[s.get('id') for s in senses if s.get('id')],
                        'synset_ids':[s.get('synset') for s in senses if s.get('synset')],
                    }
    return out

def main():
    if len(sys.argv)!=3:
        raise SystemExit('usage: validate_oewn_archive.py ARCHIVE.zip source_records_500.json')
    zpath=pathlib.Path(sys.argv[1]); records=json.loads(pathlib.Path(sys.argv[2]).read_text())
    sha=hashlib.sha256(zpath.read_bytes()).hexdigest()
    entries=load_entries(zpath)
    failures=[]
    for r in records:
        src=(entries.get(r['entry']) or {}).get(r['pos'])
        if not src:
            failures.append({'entry':r['entry'],'error':'missing spelling/POS'}); continue
        if src['sense_keys'] != r.get('sense_keys',[]):
            failures.append({'entry':r['entry'],'error':'sense key mismatch','archive':src['sense_keys'],'record':r.get('sense_keys',[])})
        if src['synset_ids'] != r.get('synset_ids',[]):
            failures.append({'entry':r['entry'],'error':'synset ID mismatch','archive':src['synset_ids'],'record':r.get('synset_ids',[])})
    report={'archive_sha256':sha,'expected_sha256':EXPECTED_SHA256,'fingerprint_match':sha==EXPECTED_SHA256,'records_checked':len(records),'failures':failures}
    print(json.dumps(report,indent=2))
    if failures or sha!=EXPECTED_SHA256: raise SystemExit(1)
if __name__=='__main__': main()
