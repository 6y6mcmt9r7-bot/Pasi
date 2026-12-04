#!/bin/bash
# Final render of every shot into renders/shots/<shot>/NNNN.png (skips shots already complete)
cd "$(dirname "$0")"
OUT=../renders/shots
mkdir -p $OUT
for s in $(python3 -c "import timeline as T; print(' '.join(x[0] for x in T.SHOTS))"); do
  N=$(python3 -c "import timeline as T; r,_=T.shot_ranges(); print({x['shot']:x['frames'] for x in r}['$s'])")
  if [ -f $OUT/$s/$(printf %04d $N).png ]; then echo "skip $s"; continue; fi
  T0=$(date +%s)
  python3 shots2.py $s $OUT > $OUT/$s.log 2>&1 && echo "done $s ($N fr, $(( $(date +%s)-T0 ))s)" || echo "FAIL $s"
done
