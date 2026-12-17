#!/usr/bin/env bash
# One-shot: diagnose -> install klayout/gdsfactory hooks -> verify. Log goes next to this script.
#   bash setup_klayout_wsl.sh            # diagnose + setup + verify
#   bash setup_klayout_wsl.sh --diag     # diagnose only (installs nothing)
cd "$(dirname "$0")" || exit 1
mkdir -p logs; TMPDIR_DIAG="/tmp/klayout_diag_$$"; LOG="logs/setup_$(date +%Y%m%d_%H%M%S).log"
{
echo "### host";  uname -a; grep PRETTY /etc/os-release; echo "DISPLAY=$DISPLAY WAYLAND=$WAYLAND_DISPLAY"
echo "### tools"; for t in klayout magic netgen ngspice xschem python3 pip3 git; do printf '%-8s' $t; (command -v $t || echo MISSING); done
echo "### versions"; klayout -v 2>&1 | head -1; python3 -V; magic --version 2>&1 | head -1
echo "### klayout python"
cat > "$TMPDIR_DIAG.py" <<'PY'
import sys, pya
print("embedded python", sys.version.split()[0])
try:
    import gdsfactory; print("gdsfactory", gdsfactory.__version__)
except Exception as e: print("gdsfactory: NOT importable:", e)
print("libraries:", pya.Library.library_names())
PY
klayout -b -r "$TMPDIR_DIAG.py" 2>&1 | tail -8; rm -f "$TMPDIR_DIAG.py"
echo "### PDK"; ls -d ~/eda_tools/pdk/share/pdk/sky130A 2>&1; ls ~/eda_tools/pdk/share/pdk/sky130A/libs.tech/klayout 2>&1
echo "### env"; echo "KLAYOUT_PATH=$KLAYOUT_PATH"; echo "PDK_ROOT=$PDK_ROOT"
if [ "${1:-}" != "--diag" ]; then
  echo "### setup"; bash install/install_eda.sh --only klayout,klayout_pdk
  echo "### verify"; bash install/90_verify.sh
fi
} 2>&1 | tee "$LOG"
echo; echo "Log: $PWD/$LOG  (gui test: source env/sky130.env && klayout -e)"
