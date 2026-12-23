#!/usr/bin/env python3
"""Rebuild the silent, clock-synchronized film strips from the paper replays."""
from pathlib import Path
import argparse
import hashlib
import os
import subprocess
from common import SITE, DATA, load_json, dump_json, die

FILMS = {
    "rescues": (["c01", "c02", "c03"], ("Base", "L1"), 382, 0, 384),
    "mug": (["c06"], ("Base", "L3 full", "L3 half"), 480, 6, 486),
}
SPEED = 3
ROOT = SITE / "assets" / "showcase"
INDEX = DATA / "showcase.json"

def sha(file):
    return hashlib.sha256((SITE / file).read_bytes()).hexdigest()

def build(check=False):
    ff = os.getenv('FFMPEG', 'ffmpeg')
    meta = load_json(DATA / 'media.json')['clips']
    clips = load_json(DATA / 'site_data.json')['clips']
    ROOT.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, (ids, cols, size, left, stride) in FILMS.items():
        if len({(meta[k]['duration_s'],meta[k]['fps']) for k in ids}) != 1:
            die("Mismatched replay clocks")
        sources = {meta[k]['video']:sha(meta[k]['video']) for k in ids}
        prep, labels, pos, files = [], [], [], []
        for j,k in enumerate(ids):
            c, m = clips[k], meta[k]
            if m['video'] != 'assets/video/' + c['file']:
                die(k + ': video name mismatch')
            expect = ('failure','success') if name == 'rescues' else ('success','failure','success')
            if [(p['policy'],p['result']) for p in c['panels'][:len(cols)]] != list(zip(cols,expect)):
                die(k + ': expected policy or outcome changed')
            files.extend(['-i',str(SITE / m['video'])])
            prep.append(f'[{j}:v]split={len(cols)}'+''.join(f'[v{j}_{i}]' for i in range(len(cols))))
            for i in range(len(cols)):
                lab = f'[c{j}_{i}]'
                prep.append(f'[v{j}_{i}]crop={size}:{size}:{left+i*stride}:58'+lab)
                labels.append(lab)
                x,y = (j,i) if len(ids)>1 else (i,0)
                pos.append(f'{x*(size+6)}_{y*(size+6)}')
        movie, poster = (ROOT / (name+ext) for ext in ('.mp4','.jpg'))
        prep.append(''.join(labels)+f'xstack=inputs={len(labels)}:layout={"|".join(pos)}:fill=white,'
                    f'setpts=(PTS-STARTPTS)/{SPEED},fps=30[v]')
        if not check:
            run = [ff, '-hide_banner', '-loglevel','error','-y']
            subprocess.run(run+files+['-filter_complex',';'.join(prep),'-map','[v]','-an','-map_metadata','-1',
                '-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
            subprocess.run(run+['-sseof','-0.16','-i',str(movie),'-frames:v','1','-q:v','2',str(poster)],check=True)
        records[name] = dict(ids=ids, columns=cols, speed=SPEED, width=size*3+12, height=(2*size+6 if name=='rescues' else size),
                             video=movie.relative_to(SITE).as_posix(), poster=poster.relative_to(SITE).as_posix(),
                             originals=sources, sha256=sha(movie), poster_sha256=sha(poster))
    if check:
        if dump_json(records)!=INDEX.read_text(encoding='utf-8'):
            die('Showcase reels or their sources changed. Rebuild after verifying panel identities.')
    else:
        INDEX.write_text(dump_json(records),encoding='utf-8')
    print("showcase: verified replay sources, panel outcomes and both silent reels")

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    build(cli.parse_args().check)
