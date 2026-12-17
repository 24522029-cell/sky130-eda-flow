#!/usr/bin/env bash
# KLayout GUI diagnosis on WSLg.
#   bash tools/klayout_gui_diag.sh info [file.gds]   # facts only, changes nothing
#   bash tools/klayout_gui_diag.sh reset             # back up ~/.klayout config (saved dock/window layout) and start clean
#   bash tools/klayout_gui_diag.sh run <variant> [file.gds]
#        variants: xcb | xcb-sw | wayland | noscale
cd "$(dirname "$0")/.." || exit 1
mkdir -p logs; LOG="logs/gui_diag_$(date +%Y%m%d_%H%M%S).log"
source env/sky130.env 2>/dev/null
cmd="${1:-info}"; shift || true
case "$cmd" in
info)
  {
  echo "### session"; echo "DISPLAY=$DISPLAY WAYLAND_DISPLAY=$WAYLAND_DISPLAY XDG_SESSION_TYPE=$XDG_SESSION_TYPE QT_QPA_PLATFORM=$QT_QPA_PLATFORM"
  echo "QT_SCALE_FACTOR=$QT_SCALE_FACTOR QT_AUTO_SCREEN_SCALE_FACTOR=$QT_AUTO_SCREEN_SCALE_FACTOR GDK_SCALE=$GDK_SCALE"
  echo "### wslg"; ls -la /mnt/wslg 2>&1 | head -5; ls -la /tmp/.X11-unix 2>&1 | head
  echo "### klayout"; klayout -v 2>&1 | head -1; readlink -f "$(command -v klayout)"
  echo "### qt libs"; ldd "$(command -v klayout)" 2>/dev/null | grep -iE "libQt|libruby|libpython" | head
  dpkg -l 2>/dev/null | grep -iE "^ii +(klayout|libqt[56]core|qt[56]-qpa|qt[56]-wayland|libqt[56]waylandclient)" | awk '{print $2, $3}'
  echo "### gl"; (command -v glxinfo >/dev/null && glxinfo -B 2>&1 | head -12) || echo "glxinfo not installed (sudo apt install mesa-utils)"
  echo "### user config"; ls -la ~/.klayout 2>&1 | head; ls -la ~/.klayout/klayoutrc 2>&1
  f="${1:-}"; [ -z "$f" ] && f="$(find "$HOME" /mnt/c/Users -maxdepth 6 -name 'fa_tg*.gds' 2>/dev/null | head -5)"
  echo "### gds content: $f"
  for g in $f; do
    t="$(mktemp /tmp/gdsinfo_XXXX.py)"
    cat > "$t" <<'PY'
import sys, pya
ly = pya.Layout(); ly.read(GDS)
print("file", GDS, "dbu", ly.dbu)
for c in ly.top_cells():
    n = sum(ly.cell(c.cell_index()).shapes(li).size() for li in ly.layer_indexes()) if False else 0
    print(" top", c.name, "bbox_um", c.dbbox(), "cells", ly.cells())
    tot = 0
    for li in ly.layer_indexes():
        it = c.begin_shapes_rec(li); k = 0
        while not it.at_end(): k += 1; it.next()
        tot += k
    print("  total shapes (all levels):", tot)
PY
    klayout -b -r "$t" -rd GDS="$g" 2>&1 | tail -8; rm -f "$t"
  done
  } 2>&1 | tee "$LOG"; echo "Log: $PWD/$LOG" ;;
reset)
  ts=$(date +%Y%m%d_%H%M%S)
  for x in ~/.klayout/klayoutrc ~/.klayout/klayout.xml; do [ -e "$x" ] && mv "$x" "$x.bak.$ts" && echo "moved $x -> $x.bak.$ts"; done
  echo "Done. Start again: bash tools/klayout_gui_diag.sh run xcb <file.gds>" ;;
run)
  v="${1:-xcb}"; shift || true
  case "$v" in
    xcb)     export QT_QPA_PLATFORM=xcb ;;
    xcb-sw)  export QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 QT_XCB_GL_INTEGRATION=none ;;
    wayland) export QT_QPA_PLATFORM=wayland ;;
    noscale) export QT_QPA_PLATFORM=xcb QT_AUTO_SCREEN_SCALE_FACTOR=0 QT_SCALE_FACTOR=1 ;;
    *) echo "variant?"; exit 1 ;;
  esac
  echo "variant=$v QT_QPA_PLATFORM=$QT_QPA_PLATFORM  (log: $LOG)"
  exec klayout -e -n sky130 "$@" 2>&1 | tee "$LOG" ;;
*) sed -n 2,9p "$0" ;;
esac
