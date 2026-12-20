#!/usr/bin/env bash
# make_hip_circle_card.sh - rebuild the two hip-circle warm-up cards from scratch with the final values (2026-11-23).
#   T_UI_Warmup_Hip_Circle_Tile.png (1254x1254) and T_UI_Warmup_Hip_Circle_Tile_Long.png (1201x1310) -> $CARD_WORK/out/
# Needs: BPY  = a Python 3.11 that has the bpy 5.0.1 module (pip install bpy==5.0.1)
#        MPFB_DATA = .../mpfb2/src/mpfb/data (MakeHuman CC0 assets, only the data folder is read)
#        PY3  = a Python with numpy, Pillow and scipy (default: python3)
#        CARD_WORK = work folder (default: ./work)
# Takes about 4 minutes on CPU (the render step is about 3 minutes).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${BPY:?set BPY to the python that has bpy 5.0.1}"
: "${MPFB_DATA:?set MPFB_DATA to .../mpfb2/src/mpfb/data}"
export CARD_WORK="${CARD_WORK:-$PWD/work}"
PY3="${PY3:-python3}"
mkdir -p "$CARD_WORK"

# 1) body: MakeHuman base mesh + macro targets + a few shape targets, game_engine rig (UE bone names)
EXTRA='{"torso/torso-vshape-incr": 0.45, "torso/measure-shoulder-dist-incr": 0.35, "torso/torso-muscle-pectoral-incr": 0.4, "torso/torso-muscle-dorsi-incr": 0.1, "torso/measure-hips-circ-decr": 0.35, "hip/hip-scale-horiz-decr": 0.25, "stomach/stomach-tone-incr": 0.3, "arms/l-upperarm-muscle-incr": 0.4, "arms/r-upperarm-muscle-incr": 0.4, "arms/l-upperarm-shoulder-muscle-decr": 0.15, "arms/r-upperarm-shoulder-muscle-incr": 0.4}'
"$BPY" -I "$HERE/mh_build.py" -- "$MPFB_DATA" "{\"muscle\": 0.95, \"weight\": 0.5, \"extra_targets\": $EXTRA}"

# 2) pose: hands on the waist, hips pushed to the side and tilted (one moment of a hip circle)
"$BPY" -I "$HERE/card_pose.py" -- '{"shift": 0.085, "roll": -8.5, "spine": [5.0, 5.5, 4.5], "clav_down": 8.0, "hand_z": 1.085, "finger_down": 0.32, "finger_fwd": 0.9, "curl": 14.0, "pole_l": [1.0, 0.95, -0.25]}'

# 3) studio render (Cycles CPU, 40 samples) + figure mask + projected landmarks -> $CARD_WORK/final_*
"$BPY" -I "$HERE/card_render.py" -- '{"samples": 40, "rx": 1400, "ry": 1380, "exposure": -1.9, "body_rgb": [72, 71, 70], "body_spec": 0.6, "body_rough": 0.42, "world_str": 0.45, "key_loc": [-3.0, -3.2, 4.6], "key_size": 2.2, "key_w": 1100, "fill_loc": [3.2, -3.0, 1.6], "fill_w": 140, "top_w": 160, "mask": true}'

# 4) card PNGs: background colours like the UI team cards, crop, orange ring arrow (back half behind the body), rounded frame
"$PY3" -I "$HERE/card_compose.py" '{"ring_a_m": 0.37, "core_r": 13.5, "outline": 6.0, "ring_ratio": 0.31, "ring_up_m": 0.06, "frac_tile": 0.79}'
echo "CARDS in $CARD_WORK/out"
