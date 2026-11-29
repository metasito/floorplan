#!/bin/zsh
# Final renders of the alternative schemes (schemes.py), into out_schemes/<scheme>/raw, each finished
# with post.py as soon as its views are done. Stills for every scheme first, then the panoramas, so
# the photographs are all ready before the long panorama pass.
# Every view is its own Blender run: views already in raw/ are skipped (so a stopped run resumes),
# and a render that hangs past LIMIT seconds is killed and tried once more.
# With no arguments it also renders the bathrooms of every scheme (warm included) with large-format
# porcelain walls (schemes.LARGE), into out_schemes/<scheme>_large.
# Usage: render_schemes.sh [scheme ...]      (default: nordic terracotta graphite, then the *_large baths)
here=${0:A:h}
cd "$here"
B=/Applications/Blender.app/Contents/MacOS/Blender
PY=$here/../.venv/bin/python
LOG=$here/out_schemes/render.log
LIMIT=2400
typeset -A NAME
NAME=(nordic "Nordico chiaro" terracotta "Terracotta e noce" graphite "Calce e grafite")
for s in warm nordic terracotta graphite; do     # the bathrooms again in large-format porcelain
  NAME[${s}_large]="${NAME[$s]:-Caldo mediterraneo} - gres grande"
done
schemes=("$@"); (( $#schemes )) || schemes=(nordic terracotta graphite)
large=(warm_large nordic_large terracotta_large graphite_large)
(( $# )) && large=()
python3 schemes.py >/dev/null
STILL=(--samples 768 --noise 0.008 --res 2400 1600)
PANO=(--pano-samples 512 --noise 0.012 --pano-res 4096 2048)
mkdir -p out_schemes/logs

one() {       # scheme, view, then shoot.py arguments; 0 when the image exists afterwards
  local s=$1 v=$2; shift 2
  local raw=$here/out_schemes/$s/raw
  local log=$here/out_schemes/logs/$s-$v.log
  [[ -f $raw/$v.png ]] && return 0
  mkdir -p "$raw"
  echo "=== $(date '+%H:%M:%S') $s $v" | tee -a "$LOG"
  $B -b --factory-startup --disable-autoexec --python shoot.py -- \
      --config "$here/../configurator/layouts/${NAME[$s]}.json" --out "$raw" --views $v "$@" \
      > "$log" 2>&1 &
  local pid=$! t=0
  while kill -0 $pid 2>/dev/null; do
    sleep 10; (( t += 10 ))
    if (( t > LIMIT )); then
      kill $pid; sleep 5; kill -9 $pid 2>/dev/null
      echo "killed $s $v after ${t}s" | tee -a "$LOG"
    fi
  done
  grep -E "Traceback|Error|rendered" "$log" | tee -a "$LOG"
  [[ -f $raw/$v.png ]]
}

batch() {     # scheme, views..., then -- and shoot.py arguments
  local s=$1; shift
  local views=() v todo=0
  while [[ $1 != -- ]]; do views+=$1; shift; done; shift
  for v in $views; do
    [[ -f $here/out_schemes/$s/$v.jpg ]] || todo=1
    one $s $v "$@" || one $s $v "$@"
  done
  (( todo )) && $PY post.py "$here/out_schemes/$s/raw" "$here/out_schemes/$s" >/dev/null
}

for s in $schemes; do
  batch $s living_day kitchen_day hall bedroom1 bedroom2 bath1 bath2 living_dusk \
      balcony_a balcony_b cutaway topplan -- $STILL
done
for s in $large; do
  batch $s bath1 bath2 -- $STILL
done
for s in $large; do
  batch $s pano_bath1 pano_bath2 -- $PANO
done
for s in $schemes; do
  batch $s pano_living pano_dining pano_hall pano_bedroom1 pano_bedroom2 pano_bath1 pano_bath2 \
      pano_balcony -- $PANO
done
echo "=== $(date '+%H:%M:%S') all done" | tee -a "$LOG"
