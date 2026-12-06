from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description='Rebuild the Paint Fiction Goth vocabulary artifact.')
    ap.add_argument('--wordnet-root',required=True,help='Open English WordNet 2025 src/yaml directory')
    ap.add_argument('--wordnet-archive',default=None,help='Optional OEWN 2025 source ZIP for SHA-256 fingerprinting')
    ap.add_argument('--out',required=True)
    args=ap.parse_args()
    here=Path(__file__).resolve().parent
    root=here.parent
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    subprocess.run([
        sys.executable,str(here/'acquire_goth.py'),
        '--wordnet-root',args.wordnet_root,
        '--seeds',str(root/'editorial_search_seeds.json'),
        '--curation',str(root/'editorial_curation.json'),
        '--out',str(out),
    ],check=True)
    cmd=[
        sys.executable,str(here/'enrich_phonetics.py'),
        '--selection',str(out/'selection_manifest.json'),
        '--wordnet-root',args.wordnet_root,
        '--curation',str(root/'editorial_curation.json'),
        '--out',str(out),
    ]
    if args.wordnet_archive:
        cmd += ['--wordnet-archive',args.wordnet_archive]
    subprocess.run(cmd,check=True)

if __name__=='__main__':
    main()
