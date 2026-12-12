"""Create the original verifier input ZIP from locally regenerated, hash-matching R50R1 ledgers.
No data acquisition, scientific calculation, or changes to the original baseline.
"""
import csv, hashlib, sys, zipfile
from pathlib import Path
root = Path(__file__).resolve().parent
outputs, destination = map(Path, sys.argv[1:])
expected = {(r['month'], r['file']): r for r in csv.DictReader((root.parent/'temporal_holdout'/'REPLAY_EXPECTED.csv').open())}
entries = []
for month in ('2026-02', '2026-08'):
    for name in ('days_PRIVATE.csv', 'coverage.csv'):
        path = outputs/month/name
        meta = expected[month, name]
        data = path.read_bytes()
        if len(data) != int(meta['bytes']) or hashlib.sha256(data).hexdigest() != meta['sha256']:
            raise SystemExit(f'HOLD: regenerated reference does not match archived hash: {month}/{name}')
        entries.append((month+'/'+name, data))
destination.parent.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED) as archive:
    for name, data in entries: archive.writestr(name, data)
print('Verified four locked ledger hashes; local reference ZIP created. Do not redistribute detailed ledgers.')
