#!/bin/bash
# Render a mid-shot still of every shot at half resolution into renders/preview/
cd "$(dirname "$0")"
OUT=../renders/preview
for s in $(python3 -c "import timeline as T; print(' '.join(x[0] for x in T.SHOTS))"); do
  F=$(python3 -c "import timeline as T; r,_=T.shot_ranges(); print({x['shot']:x['frames'] for x in r}['$s']//2+1)")
  PREVIEW=1 python3 shots.py $s $OUT --still $F > $OUT/$s.log 2>&1 && echo "ok $s" || { echo "FAIL $s"; grep -E "Error|line [0-9]+" $OUT/$s.log | tail -4; }
done
