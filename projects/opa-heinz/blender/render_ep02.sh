#!/bin/bash
# Final EP02 render into renders/ep02/<shot>/NNNN.png. Resumable (existing frames are kept).
# Usage: render_ep02.sh [shot ...]   (no args = all shots)
cd "$(dirname "$0")"
OUT=../renders/ep02
mkdir -p $OUT
SHOTS="$*"
[ -z "$SHOTS" ] && SHOTS=$(python3 -c "import timeline_ep02 as T; print(' '.join(x[0] for x in T.SHOTS))")
for s in $SHOTS; do
  N=$(python3 -c "import timeline_ep02 as T; r,_=T.shot_ranges(); print({x['shot']:x['frames'] for x in r}['$s'])")
  L=$N; [ "${STEP:-1}" = 2 ] && [ $((N % 2)) = 0 ] && L=$((N-1))
  if [ -f $OUT/$s/$(printf %04d $L).png ]; then echo "skip $s"; continue; fi
  T0=$(date +%s)
  python3 shots_ep02.py $s $OUT >> $OUT/$s.log 2>&1 && echo "done $s ($N fr, $(( $(date +%s)-T0 ))s)" || echo "FAIL $s"
done
