#!/usr/bin/env bash
# Self-contained KLayout (conda-forge, own Qt + Python 3.12) + gdsfactory for the Mabrains PCells.
# Use when the distro klayout GUI misbehaves under WSLg, or when system python (3.14) has no gdsfactory wheels.
# Downloads micromamba from micro.mamba.pm and packages from conda-forge / PyPI (needs outbound internet from WSL).
source "$(dirname "$0")/lib.sh"
MM="$EDA_ROOT/micromamba"; ENVP="$EDA_ROOT/conda-klayout"
if [ ! -x "$MM/bin/micromamba" ]; then
  mkdir -p "$MM"; log "fetching micromamba"
  curl -fsSL https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$MM" bin/micromamba
fi
[ -d "$ENVP/conda-meta" ] || "$MM/bin/micromamba" create -y -p "$ENVP" -c conda-forge "python=3.12" "klayout>=0.30" pip
kv="$("$ENVP/bin/klayout" -v 2>&1 | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"; log "conda klayout $kv"
echo "klayout==$kv" > "$ENVP/constraints.txt"      # keep pip from replacing the conda klayout
"$ENVP/bin/pip" install -c "$ENVP/constraints.txt" "gdsfactory==$GDSFACTORY_VERSION" "kfactory==$KFACTORY_VERSION" \
  || warn "gdsfactory install failed; SKY130_FA PCells still work"
"$ENVP/bin/pip" list 2>/dev/null | grep -iE "^(klayout|gdsfactory|kfactory) "
log "test: bash flow/klayout-sky130 --check"
