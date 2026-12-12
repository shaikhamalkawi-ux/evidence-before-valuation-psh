#!/usr/bin/env python3
"""Prepare local inputs for the original January pilot, from a completed R49 run.
No private source or witness output is published. This prepares new local manifests;
it does not recreate the historical archive manifests or attest historical byte identity.
"""
import argparse, hashlib, json, shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('original',type=Path,help='working copy of original/ after run_all.py --inputs');p.add_argument('local_pilot',type=Path,help='new local output directory outside a public Git checkout');a=p.parse_args()
R=a.original.resolve();P=a.local_pilot.resolve();Q=P/'Private_QA'
assert not Q.exists(), 'Refuse to overwrite local pilot ledgers'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
# These are archived historical fingerprints, not freshly selected target values.
for path,h in json.loads((R/'frozen_ledger_hashes.json').read_text()).items():
    assert sha(R/path)==h, 'Frozen R47R1 ledger mismatch: '+path
summary=json.loads((R/'release/summary.json').read_text());qa=json.loads((R/'release/independent_QA.json').read_text())
assert summary['updated_proven']==17921 and qa['remaining_query_status']=='CERTIFIED_AFFIRMATIVE_FULL_FIBER_RELAXATION'
assert summary['pla']['all']['pla_resolved']==461879
Q.mkdir(parents=True)
for name in ['additional_witnesses_PRIVATE.csv','pla_day_results.csv']:
    shutil.copy2(R/'release'/name,Q/name)
(Q/'FINAL_R49_CLASSIFICATION.json').write_text(json.dumps({'necessary_abstentions':summary['updated_proven'],'scope':'Locally derived from completed original R49 replay; not the historical file bytes'},indent=2)+'\n')
paths=['results/r47r1/unresolved_witness_audit.csv','results/r47r1/day_window_margin.csv','results/days.csv','results/cohort.csv']
manifest=R/'R47R1_SHA256SUMS.txt'
assert not manifest.exists(), 'Preserve existing source manifest; use an empty working copy'
manifest.write_text(''.join(sha(R/n)+'  '+n+'\n' for n in paths))
(P/'SHA256SUMS.txt').write_text(''.join(sha(Q/n)+'  Private_QA/'+n+'\n' for n in ['additional_witnesses_PRIVATE.csv','FINAL_R49_CLASSIFICATION.json','pla_day_results.csv']))
print('Prepared local input paths:',R,Q,P/'outputs')
