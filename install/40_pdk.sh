#!/usr/bin/env bash
# SKY130A PDK through open_pdks (30+ minutes, ~30 GB while building). Installed to $EDA_ROOT/pdk/share/pdk
source "$(dirname "$0")/lib.sh"
PDK_DIR="$EDA_ROOT/pdk/share/pdk"
if [ -d "$PDK_DIR/sky130A" ] && [ -z "${FORCE:-}" ]; then log "sky130A already installed: $PDK_DIR"; exit 0; fi
git_get open_pdks "$OPEN_PDKS_URL" "${OPEN_PDKS_REF:-}"
cd "$EDA_ROOT/open_pdks"
./configure --prefix="$EDA_ROOT/pdk" --enable-sky130-pdk --with-sky130-variants=A
make -j"$JOBS"
make install
log "PDK ready: $PDK_DIR"
