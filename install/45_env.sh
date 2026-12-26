#!/usr/bin/env bash
# Environment: hook env/sky130.env into ~/.bashrc, give xschem/ngspice their PDK startup files if absent.
source "$(dirname "$0")/lib.sh"
hook_bashrc
set +e; source "$FLOW_ROOT/env/sky130.env"; set -e
[ -n "${PDK_ROOT:-}" ] || die "PDK_ROOT not found; install the pdk module first"
mkdir -p "$HOME/.xschem"
# The PDK xschemrc adds its own directory to the symbol path (info script), so it must be sourced in place, not copied.
x="$PDK_ROOT/sky130A/libs.tech/xschem/xschemrc"; rc="$HOME/.xschem/xschemrc"
if [ -f "$x" ] && { [ ! -f "$rc" ] || cmp -s "$x" "$rc"; }; then
  printf 'source {%s}\nset netlist_type spice\n' "$x" > "$rc"
  # cells in designs/ can be placed as instances: <CELL>/<CELL>.sym
  echo 'if {[info exists env(FLOW_ROOT)]} { append XSCHEM_LIBRARY_PATH :$env(FLOW_ROOT)/designs }' >> "$rc"; log "xschemrc -> $x"
fi
s="$PDK_ROOT/sky130A/libs.tech/ngspice/spinit";  [ -f "$s" ] && [ ! -f "$HOME/.spiceinit" ]        && { cp "$s" "$HOME/.spiceinit"; log ".spiceinit copied"; }
log "open a new shell or: source $FLOW_ROOT/env/sky130.env"
