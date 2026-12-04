#!/bin/bash
# preview stills of every v2 shot (mid-shot) -> $1
cd "$(dirname "$0")"
OUT=${1:-../renders/stills2}
mkdir -p $OUT
for s in $(python3 -c "import timeline as T; print(' '.join(x[0] for x in T.SHOTS))"); do
  N=$(python3 -c "import timeline as T; r,_=T.shot_ranges(); print({x['shot']:x['frames'] for x in r}['$s'])")
  F=${2:-$((N*6/10))}
  PREVIEW=1 python3 shots2.py $s $OUT --still $F > $OUT/$s.log 2>&1 && echo "ok $s" || { echo "FAIL $s"; grep -A3 Traceback $OUT/$s.log | tail -3; }
done
