#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
set +e
source "$FLOW_ROOT/env/sky130.env"
rc=0
chk() { if "${@:2}" >/dev/null 2>&1; then log "OK   $1"; else warn "FAIL $1"; rc=1; fi; }
chk "klayout binary"        have klayout
chk "PDK_ROOT/sky130A"      test -d "${PDK_ROOT:-/nonexistent}/sky130A"
chk "PDK klayout tech"      test -f "${PDK_ROOT:-/x}/sky130A/libs.tech/klayout/tech/sky130A.lyt"
chk "SKY130_FA macro"       test -f "$FLOW_ROOT/klayout/sky130_fa/pymacros/sky130_fa_pcells.lym"
if "$EDA_ROOT/venv-klayout/bin/python" -c "import gdsfactory" 2>/dev/null; then log "OK   gdsfactory venv"; else warn "INFO gdsfactory venv missing (only Mabrains PCells need it)"; fi
chk "ngspice binary" have ngspice
chk "magic binary" have magic
chk "netgen binary" have netgen
chk "xschem binary" have xschem
log "ngspice + sky130 models"
if bash "$FLOW_ROOT/tests/ngspice_smoke.sh"; then log "OK   ngspice smoke"; else warn "FAIL ngspice smoke"; rc=1; fi
log "xschem + sky130 symbols"
if bash "$FLOW_ROOT/tests/xschem_smoke.sh"; then log "OK   xschem netlist"; else warn "FAIL xschem netlist"; rc=1; fi
log "automatic via tool"
if klayout -b -r "$FLOW_ROOT/tests/via_tool_check.py"; then log "OK   via tool"; else warn "FAIL via tool (run: bash install/install_eda.sh --only klayout)"; rc=1; fi
log "PCell smoke test (klayout -b)"
export DISPLAY="${DISPLAY:-:0}"
if klayout -b -r "$FLOW_ROOT/tests/klayout_pcell_smoke.py" -rd out="$EDA_ROOT/smoke"; then log "OK   PCell smoke"; else warn "FAIL PCell smoke"; rc=1; fi
log "full check_cell run on one PCell transistor (DRC, LVS, extraction)"
if bash "$FLOW_ROOT/tests/flow_smoke.sh"; then log "OK   check_cell"; else warn "FAIL check_cell"; rc=1; fi
log "xschem testbench: netlist, simulation, table and chart (run_tb)"
if bash "$FLOW_ROOT/tests/tb_smoke.sh"; then log "OK   run_tb"; else warn "FAIL run_tb"; rc=1; fi
exit $rc
