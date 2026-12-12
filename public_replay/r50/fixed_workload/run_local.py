#!/usr/bin/env python3
"""Local convenience wrapper; does not ship or upload source or witness ledgers.
Run after temporal_holdout/holdout.py has regenerated the two monthly folders.
"""
import argparse, tempfile, zipfile
from pathlib import Path
from known_query_baseline import run
p=argparse.ArgumentParser()
p.add_argument('raw',type=Path)
p.add_argument('month_outputs',type=Path,help='Directory containing 2026-02 and 2026-08 outputs')
p.add_argument('output',type=Path)
a=p.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    archive=Path(tmp)/'local_holdout.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for month in ('2026-02','2026-08'):
            for name in ('days_PRIVATE.csv','coverage.csv'):
                z.write(a.month_outputs/month/name,month+'/'+name)
    run(a.raw,archive,a.output)
