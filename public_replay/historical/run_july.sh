#!/usr/bin/env bash
# Public replay of source-backed July computations. Use a clean local copy of this directory.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); RAW=$(realpath "${1:?Provide directory containing verified July MMS ZIPs}")
cd "$HERE"
C=code; O=results; D=inputs/july/july2022_cohort.npz
python "$C/extract_july.py" --raw "$RAW" --out inputs/july
python "$C/replay_s10_s11.py" --cohort "$D" --out "$O/S10_S11_outputs"
python "$C/replay_s12.py" --cohort "$D" --out "$O/S12_outputs"
python "$C/verify_figure2_dual.py" --cohort "$D" --out "$O/figure2_dual"
python "$C/replay_s14.py" --cohort "$D" --out "$O/S14_outputs" --frozen-dir "$C/frozen"
python "$C/replay_stage4_s12.py" --cohort "$D" --out "$O/Stage4_S12"
python "$C/replay_stage4_s12_full.py" --cohort "$D" --out "$O/Stage4_S12_full"
python "$C/replay_stage4_s13.py" --cohort "$D" --out "$O/Stage4_S13"
python "$C/replay_stage4_s13_all_widths.py" --cohort "$D" --out "$O/Stage4_S13"
python "$C/replay_stage4_departure.py" --cohort "$D" --s11-ledger "$O/S10_S11_outputs/S10_S11_policy_paths.csv" --out "$O/Stage4_departure"
python "$C/replay_stage4_s14.py" --ledger "$O/S14_outputs/S14_day_replay.csv" --out "$O/Stage4_S14_stability"
python "$C/replay_stage4_s14_moments.py" --cohort "$D" --out "$O/Stage4_S14_moments_final"
python "$C/verify_stage4_witnesses.py" --root .
