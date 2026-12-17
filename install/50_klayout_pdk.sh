#!/usr/bin/env bash
# Make KLayout see the sky130 tech + PCells.
#  A) SKY130_FA PCells (pure pya) come with this repo: nothing to install.
#  B) Mabrains PCells need gdsfactory: build a venv with pinned versions (opt-in with --with-gdsfactory).
#  C) hook env/sky130.env into ~/.bashrc
source "$(dirname "$0")/lib.sh"
WITH_GF=0; [ "${1:-}" = "--with-gdsfactory" ] && WITH_GF=1   # opt-in: Python 3.14 (Ubuntu 26.04) may lack wheels
source "$FLOW_ROOT/env/sky130.env"
[ -n "${PDK_ROOT:-}" ] || die "PDK_ROOT not found; run the pdk module first"
kd="$PDK_ROOT/sky130A/libs.tech/klayout"
[ -f "$kd/tech/sky130A.lyt" ] || die "no $kd/tech/sky130A.lyt (open_pdks built without klayout?)"
if [ ! -f "$kd/python/cells/__init__.py" ]; then
  warn "PDK klayout dir has no python/cells; cloning $SKY130_KLAYOUT_PDK_URL"
  have git || die "git missing"
  d="$EDA_ROOT/klayout_pdk"; [ -d "$d/.git" ] || git clone "$SKY130_KLAYOUT_PDK_URL" "$d"
  git -C "$d" checkout -q "$SKY130_KLAYOUT_PDK_REF"
  warn "add $d/sky130_tech to KLAYOUT_PATH in env/sky130.env"
fi
if [ $WITH_GF -eq 1 ]; then
  venv="$EDA_ROOT/venv-klayout"
  python3 -c 'import venv, ensurepip' 2>/dev/null || $SUDO apt-get install -y python3-venv python3-pip
  [ -x "$venv/bin/python" ] || python3 -m venv "$venv"
  "$venv/bin/pip" -q install --upgrade pip || warn "pip upgrade failed"
  if "$venv/bin/pip" install "gdsfactory==$GDSFACTORY_VERSION" "kfactory==$KFACTORY_VERSION" "$KLAYOUT_PIP_SPEC"; then :; else warn "gdsfactory install failed on $(python3 -V): Mabrains PCells unavailable, SKY130_FA still works"; fi
  log "gdsfactory venv: $("$venv/bin/python" -V); system: $(python3 -V)"
fi
hook_bashrc
log "done. New shell, or: source $FLOW_ROOT/env/sky130.env"
