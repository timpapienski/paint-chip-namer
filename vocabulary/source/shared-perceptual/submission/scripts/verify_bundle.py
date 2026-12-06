#!/usr/bin/env python3
from __future__ import annotations
import csv,json,pathlib,sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else pathlib.Path(__file__).resolve().parents[1])
v=json.loads((root/'perceptual_vocabulary.json').read_text()); e=v['entries']; c=json.loads((root/'counts.json').read_text())
assert len(e)==500 and len({x['text'].casefold() for x in e})==500
assert set(v['classifier']['neutral_buckets'])=={'white','pale','mid','deep','black'}
assert not c['perceptual_assignments']['underrepresented_family_mood_buckets']
assert c['perceptual_assignments']['minimum_family_mood_coverage']>=8
with (root/'perceptual_vocabulary.csv').open(encoding='utf-8') as f: assert sum(1 for _ in csv.DictReader(f))==500
with (root/'editorial_sample_50.csv').open(encoding='utf-8') as f: assert sum(1 for _ in csv.DictReader(f))==50
with (root/'perceptual_coverage.csv').open(encoding='utf-8') as f: assert sum(1 for _ in csv.DictReader(f))==75
print('PASS: 500 unique entries; 50 sample rows; 75 coverage rows; all family:mood buckets >= 8.')
